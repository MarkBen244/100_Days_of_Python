import smtplib
import unittest
from unittest.mock import Mock, patch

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


DIRECT = FlightData(176, "BUD", "BCN", "2026-12-09", "2026-12-16", stops=0)
INDIRECT = FlightData(150, "BUD", "LIS", "2026-12-09", "2026-12-16", stops=2)
CUSTOMERS = [
    {"first_name": "Ada", "last_name": "L", "email": "ada@example.com", "row_id": 2},
    {"first_name": "Bob", "last_name": "M", "email": "bob@example.com", "row_id": 3},
]


def email_manager(enabled=True):
    return NotificationManager("ACxxx", "token", FROM, TO, client=Mock(),
                               smtp_address="smtp.gmail.com", smtp_port=587, email_address="me@example.com",
                               email_password="app-password", send_emails_enabled=enabled)


class EmailContentTests(unittest.TestCase):

    def test_direct_email_contains_all_details(self):
        body = NotificationManager.format_email_body("Ada", "Barcelona", DIRECT, "EUR")
        for detail in ("Hi Ada,", "Barcelona", "From: BUD", "To: BCN", "Price: €176", "Departure: 2026-12-09",
                       "Return: 2026-12-16", "Flight type: Direct", "Stops: 0", "without any stopovers"):
            self.assertIn(detail, body)

    def test_indirect_email_mentions_stopovers(self):
        body = NotificationManager.format_email_body("Ada", "Lisbon", INDIRECT, "EUR")
        self.assertIn("Flight type: Indirect", body)
        self.assertIn("Stops: 2", body)
        self.assertIn("includes 2 stopover(s)", body)
        self.assertNotIn("without any stopovers", body)

    def test_missing_first_name_still_greets(self):
        self.assertIn("Hi there,", NotificationManager.format_email_body("", "Lisbon", DIRECT, "EUR"))

    def test_other_currency_uses_its_code(self):
        self.assertIn("Price: GBP 176", NotificationManager.format_email_body("Ada", "X", DIRECT, "GBP"))


class SendEmailsTests(unittest.TestCase):

    def test_emails_off_sends_nothing(self):
        with patch("notification_manager.smtplib.SMTP") as smtp:
            self.assertEqual(email_manager(enabled=False).send_emails(CUSTOMERS, "Barcelona", DIRECT, "EUR"), (0, 0))
        smtp.assert_not_called()

    def test_no_customers_sends_nothing(self):
        with patch("notification_manager.smtplib.SMTP") as smtp:
            self.assertEqual(email_manager().send_emails([], "Barcelona", DIRECT, "EUR"), (0, 0))
        smtp.assert_not_called()

    def test_one_private_email_per_customer_over_starttls(self):
        with patch("notification_manager.smtplib.SMTP") as smtp:
            connection = smtp.return_value.__enter__.return_value
            result = email_manager().send_emails(CUSTOMERS, "Barcelona", DIRECT, "EUR")
        self.assertEqual(result, (2, 0))
        smtp.assert_called_once_with("smtp.gmail.com", 587, timeout=30)
        connection.starttls.assert_called_once()
        connection.login.assert_called_once_with("me@example.com", "app-password")
        messages = [c.args[0] for c in connection.send_message.call_args_list]
        self.assertEqual([m["To"] for m in messages], ["ada@example.com", "bob@example.com"])  # never shared
        self.assertEqual(messages[0]["Subject"], "Flight Deal Alert!")
        self.assertIn("Hi Ada,", messages[0].get_content())
        self.assertIn("€176", messages[0].get_content())
        self.assertEqual(messages[0].get_content_charset(), "utf-8")

    def test_one_refused_recipient_does_not_stop_the_others(self):
        with patch("notification_manager.smtplib.SMTP") as smtp:
            connection = smtp.return_value.__enter__.return_value
            connection.send_message.side_effect = [
                smtplib.SMTPRecipientsRefused({"ada@example.com": (550, b"No such user")}), {}]
            result = email_manager().send_emails(CUSTOMERS, "Barcelona", DIRECT, "EUR")
        self.assertEqual(result, (1, 1))

    def test_login_failure_is_handled_and_counted(self):
        with patch("notification_manager.smtplib.SMTP") as smtp:
            smtp.return_value.__enter__.return_value.login.side_effect = smtplib.SMTPAuthenticationError(535, b"Bad")
            result = email_manager().send_emails(CUSTOMERS, "Barcelona", DIRECT, "EUR")
        self.assertEqual(result, (0, 2))

    def test_connection_failure_is_handled(self):
        with patch("notification_manager.smtplib.SMTP", side_effect=OSError("no route")):
            self.assertEqual(email_manager().send_emails(CUSTOMERS, "Barcelona", DIRECT, "EUR"), (0, 2))

    def test_logs_never_contain_customer_details_or_password(self):
        with patch("notification_manager.smtplib.SMTP") as smtp:
            smtp.return_value.__enter__.return_value.send_message.side_effect = [
                smtplib.SMTPRecipientsRefused({"ada@example.com": (550, b"No such user")}), {}]
            with self.assertLogs("notification_manager", level="INFO") as logs:
                email_manager().send_emails(CUSTOMERS, "Barcelona", DIRECT, "EUR")
        everything_logged = " ".join(logs.output)
        for private in ("ada@example.com", "bob@example.com", "Ada", "Bob", "app-password"):
            self.assertNotIn(private, everything_logged)


if __name__ == "__main__":
    unittest.main()
