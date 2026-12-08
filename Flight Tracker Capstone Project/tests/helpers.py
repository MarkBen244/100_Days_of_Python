"""Shared fake data for the tests - no real API is ever called."""
from unittest.mock import Mock


def flight_option(price, origin="BUD", destination="CDG", time="2026-12-09 06:15", layover_to=None):
    """Build one result shaped like a SerpAPI Google Flights option."""
    legs = [{"departure_airport": {"id": origin, "time": time},
             "arrival_airport": {"id": layover_to or destination, "time": "2026-12-09 08:30"}}]
    if layover_to:
        legs.append({"departure_airport": {"id": layover_to, "time": "2026-12-09 10:00"},
                     "arrival_airport": {"id": destination, "time": "2026-12-09 12:00"}})
    option = {"flights": legs}
    if price is not None:
        option["price"] = price
    return option


def fake_response(status_code=200, json_data=None, json_error=False):
    """A stand-in for requests.Response."""
    response = Mock()
    response.status_code = status_code
    response.from_cache = False
    if json_error:
        response.json.side_effect = ValueError("not JSON")
    else:
        response.json.return_value = json_data
    return response
