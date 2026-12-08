import unittest
from datetime import date
from unittest.mock import Mock

import main
from data_manager import SheetyError
from flight_search import FlightSearchError
from notification_manager import NotificationError
from tests.helpers import flight_option

TODAY = date(2026, 12, 8)
SETTINGS = {"ORIGIN_IATA": "BUD", "CURRENCY": "EUR", "ADULTS": 1, "TRIP_DURATION_DAYS": 7}
ROWS = [
    {"city": "Paris", "iataCode": "CDG", "lowestPrice": 200, "id": 2},
    {"city": "Barcelona", "iataCode": "BCN", "lowestPrice": 150, "id": 3},
    {"city": "Lisbon", "iataCode": "LIS", "lowestPrice": 100, "id": 4},
]


def search_returning(prices_by_code):
    """A fake FlightSearch: price None = no flights, an Exception = search failure."""
    def check_flights(origin, code, out_date, return_date, currency, adults):
        result = prices_by_code[code]
        if isinstance(result, Exception):
            raise result
        if result is None:
            return {"error": "no results"}
        return {"best_flights": [flight_option(result, destination=code)]}
    search = Mock()
    search.check_flights.side_effect = check_flights
    return search


def run_with(prices_by_code, rows=ROWS, dry_run=False, notifier=None, data_manager=None):
    data_manager = data_manager or Mock()
    data_manager.get_destination_data.return_value = rows
    notifier = notifier or Mock()
    search = search_returning(prices_by_code)
    with self_silenced_logs():
        summary = main.run(data_manager, search, notifier, SETTINGS, TODAY, dry_run)
    return summary, data_manager, search, notifier


class self_silenced_logs:
    """Keep test output clean."""
    def __enter__(self):
        main.logging.disable(main.logging.CRITICAL)
    def __exit__(self, *exc):
        main.logging.disable(main.logging.NOTSET)


class DateTests(unittest.TestCase):
    def test_tomorrow_and_seven_days_later(self):
        self.assertEqual(main.calculate_dates(TODAY, 7), (date(2026, 12, 9), date(2026, 12, 16)))


class RunTests(unittest.TestCase):

    def test_every_destination_searched_with_correct_codes_and_dates(self):
        _, _, search, _ = run_with({"CDG": 500, "BCN": 500, "LIS": 500})
        calls = [c.args for c in search.check_flights.call_args_list]
        self.assertEqual([c[1] for c in calls], ["CDG", "BCN", "LIS"])
        for origin, _, out_date, return_date in calls:
            self.assertEqual(origin, "BUD")
            self.assertEqual((out_date, return_date), (date(2026, 12, 9), date(2026, 12, 16)))

    def test_each_row_uses_its_own_threshold(self):
        # 180 is a deal for Paris (200) but not Barcelona (150); 90 is a deal for Lisbon (100).
        summary, data_manager, _, notifier = run_with({"CDG": 180, "BCN": 180, "LIS": 90})
        self.assertEqual(summary["deals"], 2)
        sent_to = [c.args[0].destination_airport for c in notifier.send_sms.call_args_list]
        self.assertEqual(sent_to, ["CDG", "LIS"])
        updates = [c.args for c in data_manager.update_lowest_price.call_args_list]
        self.assertEqual(updates, [(2, 180), (4, 90)])   # correct Sheety row ids

    def test_equal_and_higher_prices_do_not_qualify(self):
        summary, data_manager, _, notifier = run_with({"CDG": 200, "BCN": 151, "LIS": 999})
        self.assertEqual(summary["deals"], 0)
        notifier.send_sms.assert_not_called()
        data_manager.update_lowest_price.assert_not_called()

    def test_na_prices_are_ignored(self):
        summary, data_manager, _, notifier = run_with({"CDG": None, "BCN": None, "LIS": None})
        self.assertEqual(summary["no_flights"], 3)
        notifier.send_sms.assert_not_called()
        data_manager.update_lowest_price.assert_not_called()

    def test_failed_search_does_not_stop_other_destinations(self):
        summary, _, search, notifier = run_with({"CDG": FlightSearchError("boom"), "BCN": 100, "LIS": 50})
        self.assertEqual(search.check_flights.call_count, 3)
        self.assertEqual(summary["errors"], 1)
        self.assertEqual(notifier.send_sms.call_count, 2)

    def test_sms_sent_before_sheet_update(self):
        order = []
        notifier, data_manager = Mock(), Mock()
        notifier.send_sms.side_effect = lambda *a: order.append("sms")
        data_manager.update_lowest_price.side_effect = lambda *a: order.append("update")
        run_with({"CDG": 100, "BCN": 999, "LIS": 999}, notifier=notifier, data_manager=data_manager)
        self.assertEqual(order, ["sms", "update"])

    def test_failed_sms_means_no_sheet_update_and_others_continue(self):
        notifier = Mock()
        notifier.send_sms.side_effect = [NotificationError("rejected"), "SM2"]
        summary, data_manager, _, _ = run_with({"CDG": 100, "BCN": 100, "LIS": 999}, notifier=notifier)
        self.assertEqual(data_manager.update_lowest_price.call_args_list[0].args, (3, 100))  # only Barcelona
        self.assertEqual(data_manager.update_lowest_price.call_count, 1)
        self.assertEqual(summary["errors"], 1)

    def test_failed_sheet_update_is_reported_not_hidden(self):
        data_manager = Mock()
        data_manager.update_lowest_price.side_effect = SheetyError("HTTP 500")
        summary, _, _, _ = run_with({"CDG": 100, "BCN": 999, "LIS": 999}, data_manager=data_manager)
        self.assertEqual((summary["notified"], summary["updated"], summary["errors"]), (1, 0, 1))

    def test_dry_run_never_sends_or_updates(self):
        summary, data_manager, _, notifier = run_with({"CDG": 1, "BCN": 1, "LIS": 1}, dry_run=True)
        self.assertEqual(summary["deals"], 3)
        notifier.send_sms.assert_not_called()
        data_manager.update_lowest_price.assert_not_called()

    def test_rows_with_missing_iata_or_bad_price_are_skipped(self):
        rows = [
            {"city": "Rome", "iataCode": "", "lowestPrice": 100, "id": 5},
            {"city": "Oslo", "iataCode": "OSL", "lowestPrice": "cheap", "id": 6},
            {"city": "Lisbon", "iataCode": "LIS", "lowestPrice": 100, "id": 4},
        ]
        summary, _, search, _ = run_with({"LIS": 999}, rows=rows)
        self.assertEqual(summary["skipped"], 2)
        self.assertEqual(search.check_flights.call_count, 1)

    def test_empty_sheet(self):
        summary, _, search, _ = run_with({}, rows=[])
        self.assertEqual(summary["destinations"], 0)
        search.check_flights.assert_not_called()

    def test_text_threshold_is_compared_numerically(self):
        rows = [{"city": "Paris", "iataCode": "CDG", "lowestPrice": "200", "id": 2}]
        summary, _, _, _ = run_with({"CDG": 99}, rows=rows)   # "99" < "200" would be False as text
        self.assertEqual(summary["deals"], 1)


class IsDealTests(unittest.TestCase):
    def test_na_is_never_a_deal(self):
        self.assertFalse(main.is_deal(main.FlightData("N/A", "N/A", "N/A", "N/A", "N/A"), 100))


if __name__ == "__main__":
    unittest.main()
