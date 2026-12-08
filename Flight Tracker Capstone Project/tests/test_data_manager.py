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


if __name__ == "__main__":
    unittest.main()
