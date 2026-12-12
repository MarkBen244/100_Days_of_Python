import unittest

from flight_data import FlightData, find_cheapest_flight
from tests.helpers import flight_option

RETURN_DATE = "2026-12-16"


class FindCheapestFlightTests(unittest.TestCase):

    def test_picks_cheapest_across_best_and_other_flights(self):
        data = {
            "best_flights": [flight_option(180), flight_option(150)],
            "other_flights": [flight_option(120, time="2026-12-09 21:40"), flight_option(300)],
        }
        flight = find_cheapest_flight(data, RETURN_DATE)
        self.assertEqual(flight.price, 120)
        self.assertEqual(flight.origin_airport, "BUD")
        self.assertEqual(flight.destination_airport, "CDG")
        self.assertEqual(flight.out_date, "2026-12-09")
        self.assertEqual(flight.return_date, RETURN_DATE)

    def test_only_other_flights_present(self):
        flight = find_cheapest_flight({"other_flights": [flight_option(99)]}, RETURN_DATE)
        self.assertEqual(flight.price, 99)

    def test_destination_comes_from_last_leg_when_there_is_a_layover(self):
        data = {"best_flights": [flight_option(140, destination="LIS", layover_to="MUC")]}
        flight = find_cheapest_flight(data, RETURN_DATE)
        self.assertEqual(flight.destination_airport, "LIS")

    def test_results_with_missing_or_invalid_prices_are_ignored(self):
        data = {"best_flights": [
            flight_option(None),         # no price key at all
            flight_option("abc"),        # not a number
            flight_option(0),            # not positive
            flight_option(True),         # a bool is not a price
            flight_option(210),
        ]}
        self.assertEqual(find_cheapest_flight(data, RETURN_DATE).price, 210)

    def test_numeric_string_price_is_accepted(self):
        self.assertEqual(find_cheapest_flight({"best_flights": [flight_option("175")]}, RETURN_DATE).price, 175)

    def test_results_with_missing_airport_details_are_ignored(self):
        broken = {"price": 50, "flights": [{"departure_airport": {}, "arrival_airport": {}}]}
        no_legs = {"price": 40, "flights": []}
        data = {"best_flights": [broken, no_legs, flight_option(160)]}
        self.assertEqual(find_cheapest_flight(data, RETURN_DATE).price, 160)

    def test_no_flights_returns_na(self):
        for data in ({}, {"best_flights": [], "other_flights": []}, {"best_flights": None}):
            flight = find_cheapest_flight(data, RETURN_DATE)
            self.assertEqual(flight.price, "N/A")
            self.assertFalse(flight.is_valid())

    def test_api_error_response_returns_na(self):
        data = {"error": "Google Flights hasn't returned any results for this query."}
        self.assertEqual(find_cheapest_flight(data, RETURN_DATE).price, "N/A")

    def test_non_dict_response_returns_na(self):
        self.assertEqual(find_cheapest_flight(None, RETURN_DATE).price, "N/A")
        self.assertEqual(find_cheapest_flight(["unexpected"], RETURN_DATE).price, "N/A")

    def test_all_prices_invalid_returns_na(self):
        data = {"best_flights": [flight_option(None)], "other_flights": [flight_option("free")]}
        self.assertEqual(find_cheapest_flight(data, RETURN_DATE).price, "N/A")


class FlightDataTests(unittest.TestCase):
    def test_is_valid(self):
        self.assertTrue(FlightData(100, "BUD", "CDG", "2026-12-09", "2026-12-16").is_valid())
        self.assertFalse(FlightData("N/A", "N/A", "N/A", "N/A", "N/A").is_valid())


class StopsTests(unittest.TestCase):

    def test_direct_flight_has_zero_stops(self):
        flight = find_cheapest_flight({"best_flights": [flight_option(150)]}, RETURN_DATE)
        self.assertEqual(flight.stops, 0)
        self.assertTrue(flight.is_direct())

    def test_one_layover_means_one_stop(self):
        data = {"best_flights": [flight_option(140, destination="LIS", layover_to="MUC")]}
        flight = find_cheapest_flight(data, RETURN_DATE)
        self.assertEqual(flight.stops, 1)
        self.assertFalse(flight.is_direct())

    def test_stops_belong_to_the_cheapest_option(self):
        data = {"best_flights": [flight_option(300), flight_option(120, layover_to="VIE")]}
        flight = find_cheapest_flight(data, RETURN_DATE)
        self.assertEqual((flight.price, flight.stops), (120, 1))

    def test_no_flight_has_na_stops(self):
        self.assertEqual(find_cheapest_flight({}, RETURN_DATE).stops, "N/A")


if __name__ == "__main__":
    unittest.main()
