import logging
from datetime import date

import requests

logger = logging.getLogger(__name__)

SERPAPI_ENDPOINT = "https://serpapi.com/search"


class FlightSearchError(Exception):
    """Raised when a flight search could not be completed."""


class FlightSearch:
    # This class is responsible for talking to the Flight Search API (SerpAPI Google Flights).

    def __init__(self, api_key: str, session: requests.Session | None = None, timeout: int = 30):
        self._api_key = api_key
        # main.py passes in a cached session (requests-cache); tests pass in a fake one.
        self._session = session or requests.Session()
        self._timeout = timeout

    def check_flights(self, origin_code: str, destination_code: str, out_date: date, return_date: date,
                      currency: str = "EUR", adults: int = 1) -> dict:
        """Search for return flights and return SerpAPI's JSON response as a dict.

        One call = one SerpAPI search (unless the identical search is still cached).
        Raises FlightSearchError if the request fails.
        """
        params = {
            "engine": "google_flights",
            "departure_id": origin_code,
            "arrival_id": destination_code,
            "outbound_date": out_date.strftime("%Y-%m-%d"),
            "return_date": return_date.strftime("%Y-%m-%d"),
            "type": "1",          # 1 = round trip
            "adults": adults,
            "currency": currency,
            "hl": "en",
            "api_key": self._api_key,
        }
        route = f"{origin_code}->{destination_code}"

        try:
            response = self._session.get(SERPAPI_ENDPOINT, params=params, timeout=self._timeout)
        except requests.RequestException as error:
            # Don't include str(error): requests puts the full URL - including the api_key - in it.
            raise FlightSearchError(f"Network problem while searching {route} ({type(error).__name__}).") from None

        try:
            data = response.json()
        except ValueError:
            raise FlightSearchError(f"SerpAPI sent a non-JSON reply for {route} (HTTP {response.status_code}).") from None

        if response.status_code != 200:
            # SerpAPI explains the problem in "error" (e.g. invalid API key, bad airport code).
            message = data.get("error", "unknown error") if isinstance(data, dict) else "unknown error"
            raise FlightSearchError(f"SerpAPI error for {route} (HTTP {response.status_code}): {message}")

        if getattr(response, "from_cache", False):
            logger.info("Using cached search result for %s (no SerpAPI search used).", route)
        return data
