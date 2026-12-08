import logging
import re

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


class NotificationManager:
    # This class is responsible for sending notifications with the deal flight details.

    def __init__(self, account_sid: str, auth_token: str, from_number: str, to_number: str,
                 trial_mode: bool = True, trial_template: str = "sms_account_alerts", client=None):
        self.from_number = from_number
        self.to_number = to_number
        # Twilio trial accounts can only send predefined templates (error 572006 otherwise),
        # so in trial mode the SMS body is just a template name and the real details go to the log.
        self.trial_mode = trial_mode
        self.trial_template = trial_template
        self._client = client or Client(account_sid, auth_token)

    @staticmethod
    def format_deal_message(flight: FlightData, currency: str) -> str:
        """Build the full alert text containing all five flight details."""
        return (
            "FLIGHT DEAL ALERT!\n"
            f"A return flight has been found for {currency} {flight.price}.\n"
            f"From: {flight.origin_airport}\n"
            f"To: {flight.destination_airport}\n"
            f"Outbound: {flight.out_date}\n"
            f"Return: {flight.return_date}\n"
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
