"""Flight Deal Finder - Day 39 capstone (Part 2).

Reads destinations and price thresholds from Google Sheets (via Sheety), searches
SerpAPI Google Flights for a return trip to each one - direct flights first, then
flights with stops if there is no direct one - and when a flight is cheaper than the
sheet's "Lowest Price" it sends you an SMS (Twilio) and emails every registered
customer from the "users" sheet (Google Form sign-ups).

Run:   python main.py            (real run: may send SMS/emails and update the sheet)
       python main.py --dry-run  (searches only: no SMS, no emails, no sheet updates)
"""
import argparse
import logging
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import requests_cache
from dotenv import load_dotenv

from data_manager import DataManager, SheetyError
from flight_data import FlightData, find_cheapest_flight
from flight_search import FlightSearch, FlightSearchError
from notification_manager import NotificationError, NotificationManager

PROJECT_DIR = Path(__file__).resolve().parent
LOG_FILE = PROJECT_DIR / "flight_deals.log"
CACHE_FILE = PROJECT_DIR / "flight_cache"   # requests-cache adds ".sqlite"
CACHE_SECONDS = 3600                        # reuse identical flight searches for 1 hour

REQUIRED_SETTINGS = [
    "ORIGIN_IATA", "CURRENCY", "ADULTS", "TRIP_DURATION_DAYS",
    "SHEETY_USERNAME", "SHEETY_PASSWORD",
    "SERPAPI_API_KEY",
    "TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_VIRTUAL_NUMBER", "TWILIO_VERIFIED_NUMBER",
]
# Only needed when SEND_EMAILS=true.
EMAIL_SETTINGS = ["SMTP_ADDRESS", "SMTP_PORT", "EMAIL_ADDRESS", "EMAIL_PASSWORD"]

logger = logging.getLogger("flight_deals")


# ---------------------------------------------------------------- setup helpers

def setup_logging() -> None:
    """Log to the terminal and to flight_deals.log."""
    formatter = logging.Formatter("%(asctime)s  %(levelname)-7s %(message)s", "%Y-%m-%d %H:%M:%S")
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    log_file = logging.FileHandler(LOG_FILE, encoding="utf-8")
    log_file.setFormatter(formatter)
    logging.basicConfig(level=logging.INFO, handlers=[console, log_file], force=True)
    # Twilio's own logger prints full request details (phone numbers) at INFO - keep it quiet.
    logging.getLogger("twilio").setLevel(logging.WARNING)
    # Make sure "€" prints in a Windows terminal too.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def read_true_false(name: str, default: str) -> bool:
    """Read a true/false setting from .env, or exit with a clear message."""
    value = os.getenv(name, default).strip().lower()
    if value not in ("true", "false"):
        sys.exit(f"{name} in .env must be 'true' or 'false'.")
    return value == "true"


def load_settings() -> dict[str, Any]:
    """Read .env and return the settings. Exits with a clear message if something is wrong."""
    load_dotenv(PROJECT_DIR / ".env")

    missing = [name for name in REQUIRED_SETTINGS if not os.getenv(name, "").strip()]
    if missing:
        sys.exit(f"Missing settings in .env: {', '.join(missing)} (see .env.example).")

    # Values start as text; a few are converted to int/bool below, so the dict holds "Any" type.
    settings: dict[str, Any] = {name: os.environ[name].strip() for name in REQUIRED_SETTINGS}
    settings["ORIGIN_IATA"] = settings["ORIGIN_IATA"].upper()
    settings["CURRENCY"] = settings["CURRENCY"].upper()
    for name in ("ADULTS", "TRIP_DURATION_DAYS"):
        if not settings[name].isdigit() or int(settings[name]) < 1:
            sys.exit(f"{name} in .env must be a whole number of at least 1.")
        settings[name] = int(settings[name])

    # Prices sheet: new name SHEETY_PRICES_ENDPOINT, old name SHEETY_ENDPOINT still accepted.
    prices_endpoint = os.getenv("SHEETY_PRICES_ENDPOINT", "").strip() or os.getenv("SHEETY_ENDPOINT", "").strip()
    if not prices_endpoint:
        sys.exit("Missing settings in .env: SHEETY_PRICES_ENDPOINT (see .env.example).")
    settings["SHEETY_PRICES_ENDPOINT"] = prices_endpoint
    # Users sheet (Google Form sign-ups). Optional: without it the app simply doesn't email anyone.
    settings["SHEETY_USERS_ENDPOINT"] = os.getenv("SHEETY_USERS_ENDPOINT", "").strip()

    settings["TWILIO_TRIAL_MODE"] = read_true_false("TWILIO_TRIAL_MODE", "true")
    settings["TWILIO_TRIAL_TEMPLATE"] = os.getenv("TWILIO_TRIAL_TEMPLATE", "").strip() or "sms_account_alerts"

    # Email: off unless SEND_EMAILS=true. Only then are the SMTP settings required.
    settings["SEND_EMAILS"] = read_true_false("SEND_EMAILS", "false")
    for name in EMAIL_SETTINGS:
        settings[name] = os.getenv(name, "").strip()
    settings["EMAIL_PROVIDER"] = os.getenv("EMAIL_PROVIDER", "").strip().lower()
    if settings["SEND_EMAILS"]:
        missing = [name for name in EMAIL_SETTINGS if not settings[name]]
        if not settings["SHEETY_USERS_ENDPOINT"]:
            missing.append("SHEETY_USERS_ENDPOINT")
        if missing:
            sys.exit(f"SEND_EMAILS=true but these settings are missing: {', '.join(missing)}.")
    port = settings["SMTP_PORT"] or "587"
    if not port.isdigit():
        sys.exit("SMTP_PORT in .env must be a number (Gmail uses 587).")
    settings["SMTP_PORT"] = int(port)
    return settings


def calculate_dates(today: date, trip_days: int) -> tuple[date, date]:
    """Course-minimal strategy: leave tomorrow, come back `trip_days` later."""
    out_date = today + timedelta(days=1)
    return out_date, out_date + timedelta(days=trip_days)


# ---------------------------------------------------------------- per-row logic

def read_threshold(value) -> float | None:
    """Turn the sheet's lowestPrice into a number (None if it's blank or not a number)."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value if value > 0 else None
    if isinstance(value, str):
        try:
            number = float(value.replace(",", "").strip())
        except ValueError:
            return None
        return number if number > 0 else None
    return None


def check_destination(row: dict) -> str | None:
    """Return a reason to skip this sheet row (missing id or bad IATA code), or None if it is usable."""
    if not isinstance(row, dict) or "id" not in row:
        return "row has no Sheety id"
    iata_code = str(row.get("iataCode") or "").strip().upper()
    if not iata_code:
        return "no IATA code - fill in the 'IATA Code' column"
    if not re.fullmatch(r"[A-Z]{3}", iata_code):
        return f"IATA code {iata_code!r} is not 3 letters"
    return None


def is_deal(flight: FlightData, threshold: float) -> bool:
    """A deal = a real price that is strictly lower than the threshold."""
    if not flight.is_valid():
        return False
    return flight.price < threshold


def describe(flight: FlightData, currency: str) -> str:
    kind = "direct" if flight.is_direct() else f"{flight.stops} stop(s)"
    return (f"{currency} {flight.price} | {flight.origin_airport} -> {flight.destination_airport} ({kind}) | "
            f"out {flight.out_date} | return {flight.return_date}")


def search_cheapest_flight(flight_search: FlightSearch, settings: dict[str, Any], city: str, iata_code: str,
                           out_date: date, return_date: date) -> FlightData:
    """Course Part 2 strategy: look for direct flights first; only if there are none, allow stops.

    Raises FlightSearchError if a search fails - a failed search is NOT the same as "no flights",
    so in that case we don't fall back to the indirect search.
    """
    search_options = {"currency": settings["CURRENCY"], "adults": settings["ADULTS"]}

    logger.info("Getting direct flights to %s...", city)
    data = flight_search.check_flights(settings["ORIGIN_IATA"], iata_code, out_date, return_date,
                                       is_direct=True, **search_options)
    cheapest = find_cheapest_flight(data, return_date)
    if cheapest.is_valid():
        logger.info("Cheapest direct flight to %s: %s %s.", city, settings["CURRENCY"], cheapest.price)
        return cheapest

    logger.info("No direct flight found to %s. Looking for indirect flights...", city)
    data = flight_search.check_flights(settings["ORIGIN_IATA"], iata_code, out_date, return_date,
                                       is_direct=False, **search_options)
    cheapest = find_cheapest_flight(data, return_date)
    if cheapest.is_valid():
        logger.info("Cheapest indirect flight to %s: %s %s, number of stops: %s.",
                    city, settings["CURRENCY"], cheapest.price, cheapest.stops)
    return cheapest


def load_customers(data_manager: DataManager, settings: dict[str, Any]) -> tuple[list[dict], bool]:
    """Load the Google Form sign-ups once per run. Returns (customers, had_error)."""
    if not settings.get("SHEETY_USERS_ENDPOINT"):
        logger.info("SHEETY_USERS_ENDPOINT is not set - customer emails are skipped.")
        return [], False
    try:
        return data_manager.get_customer_emails(), False
    except SheetyError as error:
        # Flights, SMS and price updates still work without the customer list.
        logger.error("Could not load customers from the users sheet - %s", error)
        return [], True


# ---------------------------------------------------------------- main loop

def run(data_manager: DataManager, flight_search: FlightSearch, notification_manager: NotificationManager,
        settings: dict[str, Any], today: date, dry_run: bool) -> dict:
    """Check every destination in the sheet. Returns counters describing what happened."""
    summary = {"destinations": 0, "searched": 0, "no_flights": 0, "deals": 0, "sms_sent": 0,
               "emails_sent": 0, "updated": 0, "skipped": 0, "errors": 0}
    currency = settings["CURRENCY"]
    out_date, return_date = calculate_dates(today, settings["TRIP_DURATION_DAYS"])

    rows = data_manager.get_destination_data()
    summary["destinations"] = len(rows)
    if not rows:
        logger.warning("The sheet has no destinations yet - add rows with City, IATA Code and Lowest Price.")
        return summary

    customers, customer_error = load_customers(data_manager, settings)
    if customer_error:
        summary["errors"] += 1

    logger.info("Checking %d destination(s) from %s: out %s, return %s (%d adult(s), %s)%s.",
                len(rows), settings["ORIGIN_IATA"], out_date, return_date, settings["ADULTS"], currency,
                " [DRY RUN - no SMS, no emails, no sheet updates]" if dry_run else "")

    for row in rows:
        city = row.get("city", "?") if isinstance(row, dict) else "?"
        problem = check_destination(row)
        if problem:
            logger.warning("%s: skipped (%s).", city, problem)
            summary["skipped"] += 1
            continue

        # The ORIGINAL sheet value - it is compared before any update happens.
        threshold = read_threshold(row.get("lowestPrice"))
        if threshold is None:
            logger.warning("%s: skipped (Lowest Price %r is not a positive number).", city, row.get("lowestPrice"))
            summary["skipped"] += 1
            continue

        iata_code = str(row["iataCode"]).strip().upper()

        try:
            cheapest = search_cheapest_flight(flight_search, settings, city, iata_code, out_date, return_date)
        except FlightSearchError as error:
            logger.error("%s: search failed - %s", city, error)
            summary["errors"] += 1
            continue
        summary["searched"] += 1

        if not cheapest.is_valid():
            logger.info("%s (%s): no suitable flight found (direct or indirect).", city, iata_code)
            summary["no_flights"] += 1
            continue

        if not is_deal(cheapest, threshold):
            logger.info("%s: cheapest %s - not below threshold %s %s.",
                        city, describe(cheapest, currency), currency, threshold)
            continue

        # Full details always go to the terminal + log (in trial mode the SMS can't contain them).
        summary["deals"] += 1
        logger.info("DEAL! %s: %s (threshold was %s %s).", city, describe(cheapest, currency), currency, threshold)

        if dry_run:
            logger.info("%s: [DRY RUN] would send an SMS, email %d customer(s) and set row %s lowestPrice %s -> %s.",
                        city, len(customers), row["id"], threshold, cheapest.price)
            continue

        # 1. SMS to you (the owner).
        sms_ok = False
        try:
            notification_manager.send_sms(cheapest, currency)
            sms_ok = True
            summary["sms_sent"] += 1
        except NotificationError as error:
            logger.error("%s: SMS failed - %s", city, error)
            summary["errors"] += 1

        # 2. One email per registered customer (only logs a preview while SEND_EMAILS=false).
        emails_sent, emails_failed = notification_manager.send_emails(customers, city, cheapest, currency)
        summary["emails_sent"] += emails_sent
        if emails_failed:
            summary["errors"] += 1

        # 3. Update the sheet only if at least one alert went out - otherwise the next run tries again.
        if not (sms_ok or emails_sent):
            logger.error("%s: no alert was delivered, so the sheet was NOT updated.", city)
            continue
        try:
            data_manager.update_lowest_price(row["id"], cheapest.price)
        except SheetyError as error:
            logger.error("%s: alert sent, but the sheet update failed - %s", city, error)
            summary["errors"] += 1
            continue
        summary["updated"] += 1

    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Find cheap return flights and send SMS/email alerts.")
    parser.add_argument("--dry-run", action="store_true",
                        help="search and report deals, but don't send SMS/emails or update the sheet")
    args = parser.parse_args(argv)

    setup_logging()
    settings = load_settings()

    # Cache only the flight searches. api_key is left out of the cache key and not stored in the cache file.
    flight_session = requests_cache.CachedSession(
        str(CACHE_FILE), backend="sqlite", expire_after=CACHE_SECONDS,
        allowable_codes=(200,), ignored_parameters=["api_key"],
    )
    data_manager = DataManager(settings["SHEETY_PRICES_ENDPOINT"], settings["SHEETY_USERNAME"],
                               settings["SHEETY_PASSWORD"], users_endpoint=settings["SHEETY_USERS_ENDPOINT"])
    flight_search = FlightSearch(settings["SERPAPI_API_KEY"], session=flight_session)
    # Creating the Twilio client / storing SMTP settings doesn't contact anyone;
    # only send_sms() / send_emails() do, and they are never called in a dry run.
    notification_manager = NotificationManager(
        settings["TWILIO_ACCOUNT_SID"], settings["TWILIO_AUTH_TOKEN"],
        from_number=settings["TWILIO_VIRTUAL_NUMBER"], to_number=settings["TWILIO_VERIFIED_NUMBER"],
        trial_mode=settings["TWILIO_TRIAL_MODE"], trial_template=settings["TWILIO_TRIAL_TEMPLATE"],
        smtp_address=settings["SMTP_ADDRESS"], smtp_port=settings["SMTP_PORT"],
        email_address=settings["EMAIL_ADDRESS"], email_password=settings["EMAIL_PASSWORD"],
        send_emails_enabled=settings["SEND_EMAILS"],
    )
    if not args.dry_run:
        if settings["TWILIO_TRIAL_MODE"]:
            logger.info("Twilio trial mode: SMS will be the '%s' template; full deal details are in this log.",
                        settings["TWILIO_TRIAL_TEMPLATE"])
        if not settings["SEND_EMAILS"]:
            logger.info("SEND_EMAILS=false: customer emails are previewed in the log, not sent.")

    try:
        summary = run(data_manager, flight_search, notification_manager, settings, date.today(), args.dry_run)
    except SheetyError as error:
        logger.error("Could not load destinations from the sheet - %s", error)
        return 1

    logger.info("Finished: %s", ", ".join(f"{key}={value}" for key, value in summary.items()))
    return 2 if summary["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
