import unittest
from unittest.mock import Mock

from twilio.base.exceptions import TwilioRestException

from flight_data import FlightData
from notification_manager import NotificationError, NotificationManager

FLIGHT = FlightData(155, "BUD", "CDG", "2026-12-09", "2026-12-16")
FROM, TO = "+10000000000", "+36000000000"   # dummy numbers - the client is a mock, nothing is sent


def make_manager(trial_mode, client=None):
    client = client or Mock()
    client.messages.create.return_value = Mock(sid="SM123", status="queued")
    manager = NotificationManager("ACxxx", "token", FROM, TO, trial_mode=trial_mode,
                                  trial_template="sms_account_alerts", client=client)
    return manager, client


class MessageContentTests(unittest.TestCase):
    def test_message_contains_all_five_details(self):
        text = NotificationManager.format_deal_message(FLIGHT, "EUR")
        for detail in ("EUR 155", "From: BUD", "To: CDG", "Outbound: 2026-12-09", "Return: 2026-12-16"):
            self.assertIn(detail, text)


class SendSmsTests(unittest.TestCase):

    def test_full_mode_sends_details_with_correct_sender_and_recipient(self):
        manager, client = make_manager(trial_mode=False)
        self.assertEqual(manager.send_sms(FLIGHT, "EUR"), "SM123")
        kwargs = client.messages.create.call_args.kwargs
        self.assertEqual(kwargs["from_"], FROM)
        self.assertEqual(kwargs["to"], TO)
        self.assertIn("From: BUD", kwargs["body"])

    def test_trial_mode_sends_template_name_and_still_includes_sender(self):
        manager, client = make_manager(trial_mode=True)
        manager.send_sms(FLIGHT, "EUR")
        kwargs = client.messages.create.call_args.kwargs
        self.assertEqual(kwargs["body"], "sms_account_alerts")
        self.assertEqual(kwargs["from_"], FROM)   # trial sends fail with error 572003 without it
        self.assertEqual(kwargs["to"], TO)

    def test_twilio_rejection_raises_and_hides_phone_numbers(self):
        client = Mock()
        client.messages.create.side_effect = TwilioRestException(
            400, "https://api.twilio.com/x", msg="The 'To' number +36 30 123 4567 is not valid", code=21211)
        manager = NotificationManager("ACxxx", "token", FROM, TO, trial_mode=False, client=client)
        with self.assertRaises(NotificationError) as caught:
            manager.send_sms(FLIGHT, "EUR")
        self.assertIn("21211", str(caught.exception))
        self.assertNotIn("123 4567", str(caught.exception))

    def test_twilio_auth_failure_raises(self):
        client = Mock()
        client.messages.create.side_effect = TwilioRestException(401, "uri", msg="Authenticate", code=20003)
        manager = NotificationManager("ACxxx", "token", FROM, TO, client=client)
        with self.assertRaisesRegex(NotificationError, "20003"):
            manager.send_sms(FLIGHT, "EUR")


if __name__ == "__main__":
    unittest.main()
