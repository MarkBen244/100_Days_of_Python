import unittest
from datetime import date
from unittest.mock import Mock

import requests

from flight_search import SERPAPI_ENDPOINT, FlightSearch, FlightSearchError
from tests.helpers import fake_response

OUT, BACK = date(2026, 12, 9), date(2026, 12, 16)


def make_search(response=None, error=None):
    session = Mock()
    if error:
        session.get.side_effect = error
    else:
        session.get.return_value = response
    return FlightSearch("test-key", session=session), session


class FlightSearchTests(unittest.TestCase):

    def test_sends_correct_round_trip_parameters(self):
        search, session = make_search(fake_response(200, {"best_flights": []}))
        search.check_flights("BUD", "CDG", OUT, BACK, currency="EUR", adults=1)
        self.assertEqual(session.get.call_args.args[0], SERPAPI_ENDPOINT)
        params = session.get.call_args.kwargs["params"]
        self.assertEqual(params["engine"], "google_flights")
        self.assertEqual(params["departure_id"], "BUD")
        self.assertEqual(params["arrival_id"], "CDG")
        self.assertEqual(params["outbound_date"], "2026-12-09")
        self.assertEqual(params["return_date"], "2026-12-16")
        self.assertEqual(params["type"], "1")
        self.assertEqual(params["adults"], 1)
        self.assertEqual(params["currency"], "EUR")
        self.assertEqual(params["api_key"], "test-key")

    def test_returns_json(self):
        search, _ = make_search(fake_response(200, {"best_flights": [{"price": 1}]}))
        self.assertEqual(search.check_flights("BUD", "CDG", OUT, BACK), {"best_flights": [{"price": 1}]})

    def test_http_error_raises_with_serpapi_message(self):
        search, _ = make_search(fake_response(401, {"error": "Invalid API key."}))
        with self.assertRaisesRegex(FlightSearchError, "Invalid API key"):
            search.check_flights("BUD", "XXX", OUT, BACK)

    def test_non_json_reply_raises(self):
        search, _ = make_search(fake_response(502, json_error=True))
        with self.assertRaises(FlightSearchError):
            search.check_flights("BUD", "CDG", OUT, BACK)

    def test_network_error_does_not_leak_api_key(self):
        error = requests.ConnectionError("Max retries exceeded with url: /search?api_key=test-key")
        search, _ = make_search(error=error)
        with self.assertRaises(FlightSearchError) as caught:
            search.check_flights("BUD", "CDG", OUT, BACK)
        self.assertNotIn("test-key", str(caught.exception))


class DirectIndirectParameterTests(unittest.TestCase):

    def test_direct_search_asks_for_nonstop_only(self):
        search, session = make_search(fake_response(200, {}))
        search.check_flights("BUD", "CDG", OUT, BACK, is_direct=True)
        self.assertEqual(session.get.call_args.kwargs["params"]["stops"], "1")

    def test_indirect_search_allows_any_number_of_stops(self):
        search, session = make_search(fake_response(200, {}))
        search.check_flights("BUD", "CDG", OUT, BACK, is_direct=False)
        self.assertEqual(session.get.call_args.kwargs["params"]["stops"], "0")

    def test_direct_is_the_default(self):
        search, session = make_search(fake_response(200, {}))
        search.check_flights("BUD", "CDG", OUT, BACK)
        self.assertEqual(session.get.call_args.kwargs["params"]["stops"], "1")

    def test_reply_that_is_not_an_object_raises(self):
        search, _ = make_search(fake_response(200, ["unexpected"]))
        with self.assertRaises(FlightSearchError):
            search.check_flights("BUD", "CDG", OUT, BACK)


if __name__ == "__main__":
    unittest.main()
