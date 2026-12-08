import logging

import requests
from requests.auth import HTTPBasicAuth

logger = logging.getLogger(__name__)


class SheetyError(Exception):
    """Raised when talking to the Google Sheet (via Sheety) fails."""


class DataManager:
    # This class is responsible for talking to the Google Sheet (through the Sheety API).

    def __init__(self, endpoint: str, username: str, password: str,
                 session: requests.Session | None = None, timeout: int = 20):
        self._endpoint = endpoint.rstrip("/")
        self._auth = HTTPBasicAuth(username, password)
        # A plain (NOT cached) session: sheet data must always be fresh.
        self._session = session or requests.Session()
        self._timeout = timeout
        # Sheety wraps rows in a key named after the sheet tab: GET .../sheet1 -> {"sheet1": [...]}.
        # For PUT it expects the singular form; "sheet1" has no plural, so it is the same word.
        self._sheet_key = self._endpoint.split("/")[-1]
        self.destination_data: list[dict] = []

    def get_destination_data(self) -> list[dict]:
        """Download every row of the sheet.

        Returns a list like [{"city": "Paris", "iataCode": "CDG", "lowestPrice": 200, "id": 2}, ...].
        """
        data = self._send("GET", self._endpoint)
        rows = data.get(self._sheet_key) if isinstance(data, dict) else None
        if not isinstance(rows, list):
            raise SheetyError(f"Unexpected reply from Sheety: no '{self._sheet_key}' list in the response.")
        self.destination_data = rows
        return rows

    def update_lowest_price(self, row_id: int, new_price) -> None:
        """Set lowestPrice for one row (identified by Sheety's row id). Raises SheetyError on failure."""
        body = {self._sheet_key: {"lowestPrice": new_price}}
        data = self._send("PUT", f"{self._endpoint}/{row_id}", json=body)

        saved_row = data.get(self._sheet_key) if isinstance(data, dict) else None
        if not isinstance(saved_row, dict) or saved_row.get("lowestPrice") != new_price:
            raise SheetyError(f"Sheety did not confirm the new price for row {row_id}.")
        logger.info("Sheet row %s updated: lowestPrice is now %s.", row_id, new_price)

    def _send(self, method: str, url: str, json: dict | None = None) -> dict:
        """Send one request to Sheety and return the JSON reply, or raise SheetyError."""
        try:
            response = self._session.request(method, url, json=json, auth=self._auth, timeout=self._timeout)
        except requests.RequestException as error:
            raise SheetyError(f"Could not reach Sheety ({type(error).__name__}).") from None

        if response.status_code in (401, 403):
            raise SheetyError(f"Sheety refused access (HTTP {response.status_code}). "
                              "Check SHEETY_USERNAME / SHEETY_PASSWORD and that this method is enabled in Sheety.")
        try:
            data = response.json()
        except ValueError:
            data = None
        if not 200 <= response.status_code < 300:
            detail = ""
            if isinstance(data, dict) and data.get("errors"):
                detail = f": {data['errors']}"
            raise SheetyError(f"Sheety {method} failed (HTTP {response.status_code}){detail}")
        if data is None:
            raise SheetyError(f"Sheety {method} returned a reply that isn't JSON.")
        return data
