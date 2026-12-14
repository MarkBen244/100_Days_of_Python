import unittest
from unittest.mock import Mock

import requests

from data_manager import DataManager, SheetyError
from tests.helpers import fake_response

ENDPOINT = "https://api.sheety.co/0123456789abcdef0123456789abcdef/flightTracker/sheet1"
ROWS = [
    {"city": "Paris", "iataCode": "CDG", "lowestPrice": 200, "id": 2},
    {"city": "Barcelona", "iataCode": "BCN", "lowestPrice": 150, "id": 3},
]


def make_manager(*responses):
    session = Mock()
    session.request.side_effect = list(responses)
    return DataManager(ENDPOINT, "user", "secret", session=session), session


class GetDestinationDataTests(unittest.TestCase):

    def test_returns_rows_and_uses_basic_auth(self):
        manager, session = make_manager(fake_response(200, {"sheet1": ROWS}))
        self.assertEqual(manager.get_destination_data(), ROWS)
        method, url = session.request.call_args.args
        self.assertEqual((method, url), ("GET", ENDPOINT))
        auth = session.request.call_args.kwargs["auth"]
        self.assertEqual((auth.username, auth.password), ("user", "secret"))

    def test_empty_sheet_returns_empty_list(self):
        manager, _ = make_manager(fake_response(200, {"sheet1": []}))
        self.assertEqual(manager.get_destination_data(), [])

    def test_auth_failure_raises_clear_error(self):
        manager, _ = make_manager(fake_response(401, {"errors": [{"detail": "Unauthorized"}]}))
        with self.assertRaisesRegex(SheetyError, "refused access"):
            manager.get_destination_data()

    def test_unexpected_json_raises(self):
        manager, _ = make_manager(fake_response(200, {"prices": []}))
        with self.assertRaises(SheetyError):
            manager.get_destination_data()

    def test_network_error_raises_without_leaking_url(self):
        session = Mock()
        session.request.side_effect = requests.ConnectionError(f"failed to reach {ENDPOINT}")
        manager = DataManager(ENDPOINT, "user", "secret", session=session)
        with self.assertRaises(SheetyError) as caught:
            manager.get_destination_data()
        self.assertNotIn("sheety.co", str(caught.exception))


class UpdateLowestPriceTests(unittest.TestCase):

    def test_put_goes_to_the_correct_row_with_correct_body(self):
        reply = {"sheet1": {"city": "Barcelona", "iataCode": "BCN", "lowestPrice": 99, "id": 3}}
        manager, session = make_manager(fake_response(200, reply))
        manager.update_lowest_price(3, 99)
        method, url = session.request.call_args.args
        self.assertEqual(method, "PUT")
        self.assertEqual(url, f"{ENDPOINT}/3")
        self.assertEqual(session.request.call_args.kwargs["json"], {"sheet1": {"lowestPrice": 99}})

    def test_failed_update_raises(self):
        manager, _ = make_manager(fake_response(500, {"errors": [{"detail": "boom"}]}))
        with self.assertRaisesRegex(SheetyError, "HTTP 500"):
            manager.update_lowest_price(3, 99)

    def test_put_not_enabled_raises(self):
        manager, _ = make_manager(fake_response(403, {}))
        with self.assertRaises(SheetyError):
            manager.update_lowest_price(3, 99)

    def test_update_not_confirmed_raises(self):
        manager, _ = make_manager(fake_response(200, {"sheet1": {"lowestPrice": 150, "id": 3}}))
        with self.assertRaisesRegex(SheetyError, "did not confirm"):
            manager.update_lowest_price(3, 99)


PRICES_ENDPOINT = "https://api.sheety.co/0123456789abcdef0123456789abcdef/flightTracker/prices"


class PricesSheetNameTests(unittest.TestCase):
    """A sheet tab called "prices": GET uses "prices", PUT uses the singular "price" (as Sheety requires)."""

    def test_get_reads_the_plural_key(self):
        session = Mock()
        session.request.return_value = fake_response(200, {"prices": ROWS})
        manager = DataManager(PRICES_ENDPOINT, "user", "secret", session=session)
        self.assertEqual(manager.get_destination_data(), ROWS)

    def test_put_uses_the_singular_key(self):
        session = Mock()
        session.request.return_value = fake_response(200, {"price": {"lowestPrice": 147, "id": 3}})
        manager = DataManager(PRICES_ENDPOINT, "user", "secret", session=session)
        manager.update_lowest_price(3, 147)
        self.assertEqual(session.request.call_args.kwargs["json"], {"price": {"lowestPrice": 147}})
        self.assertEqual(session.request.call_args.args, ("PUT", f"{PRICES_ENDPOINT}/3"))


USERS_ENDPOINT = "https://api.sheety.co/0123456789abcdef0123456789abcdef/flightTracker/users"


def form_row(row_id, first="Ada", last="Lovelace", email="ada@example.com"):
    """A users-sheet row with the real (form-question) column names from the sheet."""
    return {"timestamp": "08/12/2026 15:00:00", "whatIsYourFirstName?": first,
            "whatIsYourLastName": last, "whatIsYourEmailAccout?": email, "id": row_id}


def make_users_manager(*responses, users_endpoint=USERS_ENDPOINT):
    session = Mock()
    session.request.side_effect = list(responses)
    return DataManager(ENDPOINT, "user", "secret", users_endpoint=users_endpoint, session=session), session


class GetCustomerEmailsTests(unittest.TestCase):

    def test_customers_retrieved_with_columns_found_by_keyword(self):
        manager, session = make_users_manager(fake_response(200, {"users": [form_row(2)]}))
        self.assertEqual(manager.get_customer_emails(), [
            {"first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.com", "row_id": 2}])
        self.assertEqual(session.request.call_args.args, ("GET", USERS_ENDPOINT))

    def test_empty_customer_list(self):
        manager, _ = make_users_manager(fake_response(200, {"users": []}))
        self.assertEqual(manager.get_customer_emails(), [])

    def test_missing_and_invalid_emails_are_skipped(self):
        rows = [form_row(2, email=""), form_row(3, email="not-an-email"), form_row(4, email="a@b"),
                form_row(5, email="ok@example.com")]
        manager, _ = make_users_manager(fake_response(200, {"users": rows}))
        self.assertEqual([c["row_id"] for c in manager.get_customer_emails()], [5])

    def test_duplicate_emails_are_removed_keeping_latest_submission(self):
        rows = [form_row(2, first="Old"), form_row(3, first="New", email="ADA@example.com")]
        manager, _ = make_users_manager(fake_response(200, {"users": rows}))
        customers = manager.get_customer_emails()
        self.assertEqual(len(customers), 1)
        self.assertEqual((customers[0]["first_name"], customers[0]["row_id"]), ("New", 3))

    def test_missing_names_become_empty_strings(self):
        row = {"whatIsYourEmailAccout?": "ada@example.com", "id": 2}
        manager, _ = make_users_manager(fake_response(200, {"users": [row]}))
        customer = manager.get_customer_emails()[0]
        self.assertEqual((customer["first_name"], customer["last_name"]), ("", ""))

    def test_no_users_endpoint_raises(self):
        manager, _ = make_users_manager(users_endpoint=None)
        with self.assertRaisesRegex(SheetyError, "SHEETY_USERS_ENDPOINT"):
            manager.get_customer_emails()

    def test_users_sheet_error_raises(self):
        manager, _ = make_users_manager(fake_response(404, {"errors": [{"detail": "Not found"}]}))
        with self.assertRaises(SheetyError):
            manager.get_customer_emails()

    def test_customer_details_are_never_logged(self):
        manager, _ = make_users_manager(fake_response(200, {"users": [form_row(2)]}))
        with self.assertLogs("data_manager", level="INFO") as logs:
            manager.get_customer_emails()
        everything_logged = " ".join(logs.output)
        for private in ("ada@example.com", "Ada", "Lovelace"):
            self.assertNotIn(private, everything_logged)


if __name__ == "__main__":
    unittest.main()
