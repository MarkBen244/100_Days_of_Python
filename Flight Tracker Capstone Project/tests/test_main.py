import unittest
from datetime import date
from unittest.mock import Mock

import main
from data_manager import SheetyError
from flight_search import FlightSearchError
from notification_manager import NotificationError
from tests.helpers import flight_option

TODAY = date(2026, 12, 8)
SETTINGS = {"ORIGIN_IATA": "BUD", "CURRENCY": "EUR", "ADULTS": 1, "TRIP_DURATION_DAYS": 7,
            "SHEETY_USERS_ENDPOINT": "https://api.sheety.co/x/flightTracker/users"}
ROWS = [
    {"city": "Paris", "iataCode": "CDG", "lowestPrice": 200, "id": 2},
    {"city": "Barcelona", "iataCode": "BCN", "lowestPrice": 150, "id": 3},
    {"city": "Lisbon", "iataCode": "LIS", "lowestPrice": 100, "id": 4},
]
CUSTOMERS = [{"first_name": "Ada", "last_name": "L", "email": "ada@example.com", "row_id": 2}]


def fake_search(direct, indirect=None):
    """A fake FlightSearch.

    `direct` / `indirect` map an IATA code to: a price, None (= no flights), or an Exception (= failure).
    Codes missing from `indirect` mean "no indirect flights either".
    """
    indirect = indirect or {}

    def check_flights(origin, code, out_date, return_date, is_direct=True, currency="EUR", adults=1):
        result = direct.get(code) if is_direct else indirect.get(code)
        if isinstance(result, Exception):
            raise result
        if result is None:
            return {"error": "Google Flights hasn't returned any results for this query."}
        if is_direct:
            return {"best_flights": [flight_option(result, destination=code)]}
        return {"best_flights": [flight_option(result, destination=code, layover_to="MUC")]}

    search = Mock()
    search.check_flights.side_effect = check_flights
    return search


def make_notifier(emails_result=(0, 0)):
    notifier = Mock()
    notifier.send_emails.return_value = emails_result
    return notifier


def run_with(direct, indirect=None, rows=ROWS, dry_run=False, notifier=None, data_manager=None,
             settings=SETTINGS, customers=CUSTOMERS):
    data_manager = data_manager or Mock()
    data_manager.get_destination_data.return_value = rows
    data_manager.get_customer_emails.return_value = customers
    notifier = notifier or make_notifier()
    search = fake_search(direct, indirect)
    main.logging.disable(main.logging.CRITICAL)   # keep test output clean
    try:
        summary = main.run(data_manager, search, notifier, settings, TODAY, dry_run)
    finally:
        main.logging.disable(main.logging.NOTSET)
    return summary, data_manager, search, notifier


def search_calls(search):
    """[(destination code, is_direct), ...] for every search that was made."""
    return [(c.args[1], c.kwargs["is_direct"]) for c in search.check_flights.call_args_list]


class DateTests(unittest.TestCase):
    def test_tomorrow_and_seven_days_later(self):
        self.assertEqual(main.calculate_dates(TODAY, 7), (date(2026, 12, 9), date(2026, 12, 16)))


class DirectAndIndirectSearchTests(unittest.TestCase):

    def test_direct_flight_found_means_no_indirect_search(self):
        summary, _, search, _ = run_with({"CDG": 500, "BCN": 500, "LIS": 500})
        self.assertEqual(search_calls(search), [("CDG", True), ("BCN", True), ("LIS", True)])
        self.assertEqual(summary["searched"], 3)

    def test_no_direct_flight_falls_back_to_indirect(self):
        summary, _, search, notifier = run_with({"CDG": None, "BCN": 999, "LIS": 999}, indirect={"CDG": 120})
        self.assertEqual(search_calls(search)[:2], [("CDG", True), ("CDG", False)])
        flight = notifier.send_sms.call_args.args[0]
        self.assertEqual((flight.price, flight.stops), (120, 1))
        self.assertEqual(summary["deals"], 1)

    def test_no_flight_at_all(self):
        summary, _, search, notifier = run_with({"CDG": None, "BCN": None, "LIS": None})
        self.assertEqual(search.check_flights.call_count, 6)     # direct + indirect for each
        self.assertEqual(summary["no_flights"], 3)
        notifier.send_sms.assert_not_called()

    def test_failed_direct_search_is_not_treated_as_no_flights(self):
        summary, _, search, _ = run_with({"CDG": FlightSearchError("HTTP 500"), "BCN": 999, "LIS": 999},
                                         indirect={"CDG": 50})
        self.assertNotIn(("CDG", False), search_calls(search))  # no indirect fallback after a failure
        self.assertEqual(summary["errors"], 1)
        self.assertEqual(summary["no_flights"], 0)

    def test_failed_indirect_search_is_reported(self):
        summary, _, _, _ = run_with({"CDG": None, "BCN": 999, "LIS": 999},
                                    indirect={"CDG": FlightSearchError("timeout")})
        self.assertEqual(summary["errors"], 1)

    def test_every_destination_searched_with_correct_codes_and_dates(self):
        _, _, search, _ = run_with({"CDG": 500, "BCN": 500, "LIS": 500})
        for call in search.check_flights.call_args_list:
            origin, _, out_date, return_date = call.args
            self.assertEqual(origin, "BUD")
            self.assertEqual((out_date, return_date), (date(2026, 12, 9), date(2026, 12, 16)))


class PriceComparisonTests(unittest.TestCase):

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
        notifier.send_emails.assert_not_called()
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


class AlertAndUpdateTests(unittest.TestCase):

    def test_deal_sends_sms_and_emails_then_updates_sheet(self):
        order = []
        notifier, data_manager = make_notifier(), Mock()
        notifier.send_sms.side_effect = lambda *a: order.append("sms")
        notifier.send_emails.side_effect = lambda *a: order.append("emails") or (1, 0)
        data_manager.update_lowest_price.side_effect = lambda *a: order.append("update")
        summary, _, _, _ = run_with({"CDG": 100, "BCN": 999, "LIS": 999}, notifier=notifier, data_manager=data_manager)
        self.assertEqual(order, ["sms", "emails", "update"])
        customers, city, flight, currency = notifier.send_emails.call_args.args
        self.assertEqual((customers, city, flight.price, currency), (CUSTOMERS, "Paris", 100, "EUR"))
        self.assertEqual((summary["sms_sent"], summary["emails_sent"], summary["updated"]), (1, 1, 1))

    def test_sheet_updated_when_sms_fails_but_an_email_succeeds(self):
        notifier = make_notifier(emails_result=(1, 0))
        notifier.send_sms.side_effect = NotificationError("rejected")
        summary, data_manager, _, _ = run_with({"CDG": 100, "BCN": 999, "LIS": 999}, notifier=notifier)
        data_manager.update_lowest_price.assert_called_once_with(2, 100)
        self.assertEqual(summary["errors"], 1)

    def test_sheet_not_updated_when_no_alert_succeeds(self):
        notifier = make_notifier(emails_result=(0, 1))
        notifier.send_sms.side_effect = NotificationError("rejected")
        summary, data_manager, _, _ = run_with({"CDG": 100, "BCN": 999, "LIS": 999}, notifier=notifier)
        data_manager.update_lowest_price.assert_not_called()
        self.assertEqual(summary["errors"], 2)

    def test_sheet_updated_after_sms_when_emails_are_off(self):
        # SEND_EMAILS=false -> send_emails() returns (0, 0); the SMS alone is enough.
        summary, data_manager, _, _ = run_with({"CDG": 100, "BCN": 999, "LIS": 999})
        data_manager.update_lowest_price.assert_called_once_with(2, 100)
        self.assertEqual(summary["errors"], 0)

    def test_failed_sheet_update_is_reported_not_hidden(self):
        data_manager = Mock()
        data_manager.update_lowest_price.side_effect = SheetyError("HTTP 500")
        summary, _, _, _ = run_with({"CDG": 100, "BCN": 999, "LIS": 999}, data_manager=data_manager)
        self.assertEqual((summary["sms_sent"], summary["updated"], summary["errors"]), (1, 0, 1))

    def test_dry_run_never_sends_or_updates(self):
        summary, data_manager, _, notifier = run_with({"CDG": 1, "BCN": 1, "LIS": 1}, dry_run=True)
        self.assertEqual(summary["deals"], 3)
        notifier.send_sms.assert_not_called()
        notifier.send_emails.assert_not_called()
        data_manager.update_lowest_price.assert_not_called()


class CustomerLoadingTests(unittest.TestCase):

    def test_customers_loaded_once_per_run(self):
        _, data_manager, _, _ = run_with({"CDG": 1, "BCN": 1, "LIS": 1})
        data_manager.get_customer_emails.assert_called_once()

    def test_customer_sheet_failure_does_not_stop_flights_or_sms(self):
        data_manager = Mock()
        data_manager.get_customer_emails.side_effect = SheetyError("HTTP 404")
        summary, _, _, notifier = run_with({"CDG": 100, "BCN": 999, "LIS": 999}, data_manager=data_manager)
        self.assertEqual(summary["sms_sent"], 1)
        self.assertEqual(notifier.send_emails.call_args.args[0], [])   # nobody to email
        self.assertEqual(summary["errors"], 1)

    def test_no_users_endpoint_means_no_customer_lookup(self):
        settings = {**SETTINGS, "SHEETY_USERS_ENDPOINT": ""}
        _, data_manager, _, _ = run_with({"CDG": 999, "BCN": 999, "LIS": 999}, settings=settings)
        data_manager.get_customer_emails.assert_not_called()


class IsDealTests(unittest.TestCase):
    def test_na_is_never_a_deal(self):
        self.assertFalse(main.is_deal(main.FlightData("N/A", "N/A", "N/A", "N/A", "N/A"), 100))


if __name__ == "__main__":
    unittest.main()
