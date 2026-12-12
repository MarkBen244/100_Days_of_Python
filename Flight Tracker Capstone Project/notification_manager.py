import logging
import re
import smtplib
from email.message import EmailMessage

import requests
from twilio.base.exceptions import TwilioException, TwilioRestException
from twilio.rest import Client

from flight_data import FlightData

logger = logging.getLogger(__name__)


class NotificationError(Exception):
    """Raised when Twilio does not accept a message."""


def _hide_phone_numbers(text: str) -> str:
    """Twilio error messages can contain phone numbers - mask them before logging."""
    return re.sub(r"\+?\d[\d ]{6,}\d", "[phone number]", text)


def _format_price(price, currency: str) -> str:
    """EUR 176 -> "€176"; other currencies keep their code, e.g. "GBP 150"."""
    return f"€{price}" if currency == "EUR" else f"{currency} {price}"


class NotificationManager:
    # This class is responsible for sending notifications with the deal flight details.

    def __init__(self, account_sid: str, auth_token: str, from_number: str, to_number: str,
                 trial_mode: bool = True, trial_template: str = "sms_account_alerts", client=None,
                 smtp_address: str = "", smtp_port: int = 587, email_address: str = "", email_password: str = "",
                 send_emails_enabled: bool = False):
        # ---- Twilio SMS (to you, the owner) ----
        self.from_number = from_number
        self.to_number = to_number
        # Twilio trial accounts can only send predefined templates (error 572006 otherwise),
        # so in trial mode the SMS body is just a template name and the real details go to the log.
        self.trial_mode = trial_mode
        self.trial_template = trial_template
        self._client = client or Client(account_sid, auth_token)

        # ---- Email (to registered customers), same smtplib approach as the Day 32/33 projects ----
        self.smtp_address = smtp_address
        self.smtp_port = smtp_port
        self.email_address = email_address
        self._email_password = email_password
        # Safety switch: while False, send_emails() only logs a preview and sends nothing.
        self.send_emails_enabled = send_emails_enabled

    # ------------------------------------------------------------------ SMS

    @staticmethod
    def format_deal_message(flight: FlightData, currency: str) -> str:
        """Build the full SMS text containing the flight details."""
        return (
            "FLIGHT DEAL ALERT!\n"
            f"A return flight has been found for {currency} {flight.price}.\n"
            f"From: {flight.origin_airport}\n"
            f"To: {flight.destination_airport}\n"
            f"Outbound: {flight.out_date}\n"
            f"Return: {flight.return_date}\n"
            f"Stops (outbound): {flight.stops}\n"
            "Book your flight while the deal is available!"
        )

    def send_sms(self, flight: FlightData, currency: str) -> str:
        """Send a deal alert by SMS. Returns Twilio's message SID if Twilio accepted it.

        "Accepted" means Twilio queued the message - not that the phone has received it yet.
        Raises NotificationError if Twilio rejects the message or can't be reached.
        """
        if self.trial_mode:
            body = self.trial_template
        else:
            body = self.format_deal_message(flight, currency)

        try:
            message = self._client.messages.create(body=body, from_=self.from_number, to=self.to_number)
        except TwilioRestException as error:
            raise NotificationError(
                f"Twilio rejected the SMS (HTTP {error.status}, error {error.code}): {_hide_phone_numbers(str(error.msg))}"
            ) from None
        except (TwilioException, requests.RequestException) as error:
            raise NotificationError(f"Could not reach Twilio ({type(error).__name__}).") from None

        logger.info("SMS accepted by Twilio (status: %s, mode: %s).", message.status,
                    "trial template" if self.trial_mode else "full details")
        return message.sid

    # ------------------------------------------------------------------ Email

    @staticmethod
    def format_email_body(first_name: str, city: str, flight: FlightData, currency: str) -> str:
        """Build the personalised email text. Direct and indirect flights get different wording."""
        greeting_name = first_name or "there"          # "Hi there," if the form left the name blank
        if flight.is_direct():
            flight_type = "Direct"
            stop_note = "This flight takes you directly to your destination without any stopovers."
        else:
            flight_type = "Indirect"
            stop_note = f"This flight includes {flight.stops} stopover(s) on the way there."

        return (
            f"Hi {greeting_name},\n\n"
            f"We found a flight deal to {city}!\n\n"
            f"From: {flight.origin_airport}\n"
            f"To: {flight.destination_airport}\n\n"
            f"Price: {_format_price(flight.price, currency)} (return trip)\n\n"
            f"Departure: {flight.out_date}\n"
            f"Return: {flight.return_date}\n\n"
            f"Flight type: {flight_type}\n"
            f"Stops: {flight.stops} (outbound journey)\n\n"
            f"{stop_note}\n\n"
            "Happy travels!\n"
        )

    def send_emails(self, customers: list[dict], city: str, flight: FlightData, currency: str) -> tuple[int, int]:
        """Email every customer separately about one deal.

        Returns (sent, failed). One customer's failure doesn't stop the others.
        Each email has a single "To" address, so customers never see each other's addresses.
        Customer names and addresses are never written to the log.
        """
        if not customers:
            logger.info("No registered customers to email.")
            return 0, 0

        if not self.send_emails_enabled:
            preview = self.format_email_body("[first name]", city, flight, currency)
            logger.info("Emails are OFF (SEND_EMAILS=false) - would email %d customer(s). Preview:\n%s",
                        len(customers), preview)
            return 0, 0

        sent = failed = 0
        try:
            # Same steps as Day 33: connect, encrypt with starttls(), log in, send.
            with smtplib.SMTP(self.smtp_address, self.smtp_port, timeout=30) as connection:
                connection.starttls()
                connection.login(self.email_address, self._email_password)

                for number, customer in enumerate(customers, start=1):
                    message = EmailMessage()                    # handles UTF-8, so "€" displays correctly
                    message["Subject"] = "Flight Deal Alert!"
                    message["From"] = self.email_address
                    message["To"] = customer["email"]
                    message.set_content(self.format_email_body(customer["first_name"], city, flight, currency))
                    try:
                        connection.send_message(message)
                        sent += 1
                    except (smtplib.SMTPRecipientsRefused, smtplib.SMTPDataError) as error:
                        # A problem with this one address - log the type only, then carry on.
                        failed += 1
                        logger.error("Email to customer %d (sheet row %s) failed: %s.",
                                     number, customer.get("row_id"), type(error).__name__)
        except smtplib.SMTPAuthenticationError:
            failed = len(customers) - sent
            logger.error("Email login was rejected. Check EMAIL_ADDRESS and EMAIL_PASSWORD "
                         "(Gmail needs an App Password, not your normal password).")
        except (smtplib.SMTPException, OSError) as error:
            # Connection problems (wrong server/port, no internet, server hung up...).
            failed = len(customers) - sent
            logger.error("Email sending stopped (%s). %d sent before the problem.", type(error).__name__, sent)

        logger.info("Emails for %s: %d sent, %d failed.", city, sent, failed)
        return sent, failed
