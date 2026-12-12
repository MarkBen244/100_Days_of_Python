import logging

logger = logging.getLogger(__name__)


class FlightData:
    # This class is responsible for structuring the flight data.

    def __init__(self, price, origin_airport, destination_airport, out_date, return_date, stops=0):
        self.price = price                              # a number, or "N/A" when no flight was found
        self.origin_airport = origin_airport            # IATA code, e.g. "BUD"
        self.destination_airport = destination_airport  # IATA code, e.g. "CDG"
        self.out_date = out_date                        # "YYYY-MM-DD"
        self.return_date = return_date                  # "YYYY-MM-DD"
        self.stops = stops                              # stops on the OUTBOUND journey (0 = direct)

    def is_valid(self) -> bool:
        """True when this object describes a real flight (not the "N/A" placeholder)."""
        return self.price != "N/A"

    def is_direct(self) -> bool:
        """True for a flight with no stopovers on the way there."""
        return self.stops == 0

    def __repr__(self) -> str:
        return (f"FlightData(price={self.price!r}, {self.origin_airport}->{self.destination_airport}, "
                f"out={self.out_date}, return={self.return_date}, stops={self.stops})")


def _no_flight() -> FlightData:
    """The placeholder returned whenever no usable flight exists."""
    return FlightData("N/A", "N/A", "N/A", "N/A", "N/A", stops="N/A")


def _parse_price(value) -> int | float | None:
    """Turn a price from the API into a positive number, or None if it isn't usable.

    SerpAPI normally sends an int (e.g. 155), but we don't trust that blindly.
    """
    if isinstance(value, bool):  # True/False are technically ints in Python - reject them
        return None
    if isinstance(value, (int, float)):
        number = value
    elif isinstance(value, str):
        try:
            number = float(value.replace(",", "").strip())
        except ValueError:
            return None
    else:
        return None
    if number <= 0:
        return None
    return int(number) if float(number).is_integer() else number


def find_cheapest_flight(data, return_date) -> FlightData:
    """Pick the cheapest valid flight from a SerpAPI Google Flights response.

    `data` is the JSON (dict) returned by FlightSearch.check_flights().
    `return_date` is the date we asked for; the first search response only
    describes the outbound legs, so we pass the return date in ourselves.

    Each option's "flights" list holds one entry per plane journey (segment), so
    the number of stops is len(flights) - 1 - the same formula the course uses.
    Returns a FlightData whose price is "N/A" if nothing usable was found.
    """
    if not isinstance(data, dict):
        logger.warning("Flight search returned no usable data.")
        return _no_flight()

    # Combine both result lists; either one may be missing or empty.
    options = []
    for key in ("best_flights", "other_flights"):
        results = data.get(key)
        if isinstance(results, list):
            options.extend(results)

    if not options:
        # SerpAPI puts a message in "error" when e.g. Google Flights has no results.
        reason = data.get("error", "no flights in the response")
        logger.info("No flights found: %s", reason)
        return _no_flight()

    cheapest = None
    for option in options:
        if not isinstance(option, dict):
            continue
        price = _parse_price(option.get("price"))
        if price is None:
            continue  # skip results without a valid price

        legs = option.get("flights")
        if not isinstance(legs, list) or not legs:
            continue
        first_leg, last_leg = legs[0], legs[-1]
        if not isinstance(first_leg, dict) or not isinstance(last_leg, dict):
            continue

        departure = first_leg.get("departure_airport") or {}
        arrival = last_leg.get("arrival_airport") or {}   # last leg = final destination after any layovers
        origin_code = departure.get("id")
        destination_code = arrival.get("id")
        departure_time = departure.get("time")            # looks like "2026-12-09 06:15"
        if not (origin_code and destination_code and isinstance(departure_time, str)):
            continue

        if cheapest is None or price < cheapest.price:
            cheapest = FlightData(
                price=price,
                origin_airport=origin_code,
                destination_airport=destination_code,
                out_date=departure_time.split(" ")[0],
                return_date=str(return_date),
                stops=len(legs) - 1,
            )

    if cheapest is None:
        logger.info("Flights were returned, but none had a valid price and airport details.")
        return _no_flight()
    return cheapest
