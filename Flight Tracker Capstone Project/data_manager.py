import logging
import re

import requests
from requests.auth import HTTPBasicAuth

logger = logging.getLogger(__name__)

# A simple "something@something.something" check - good enough to catch typos in a form answer.
EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


class SheetyError(Exception):
    """Raised when talking to the Google Sheet (via Sheety) fails."""


def _singular(sheet_name: str) -> str:
    """Sheety's JSON key for ONE row is the singular of the sheet name: prices -> price, users -> user.

    Names without a plural form (like "sheet1") stay the same.
    """
    if sheet_name.endswith("ies"):
        return sheet_name[:-3] + "y"
    if sheet_name.endswith("s"):
        return sheet_name[:-1]
    return sheet_name


def _find_column(row: dict, keyword: str) -> str | None:
    """Find the column whose name contains `keyword` (e.g. "email" matches "whatIsYourEmailAccout?").

    The users sheet is filled by a Google Form, so its column names come from the
    question text. Matching by keyword keeps working if you reword a question.
    """
    for column in row:
        if keyword in column.lower():
            return column
    return None


class DataManager:
    # This class is responsible for talking to the Google Sheet (through the Sheety API).

    def __init__(self, endpoint: str, username: str, password: str, users_endpoint: str | None = None,
                 session: requests.Session | None = None, timeout: int = 20):
        self._endpoint = endpoint.rstrip("/")                 # the prices sheet
        self._users_endpoint = users_endpoint.rstrip("/") if users_endpoint else None
        self._auth = HTTPBasicAuth(username, password)
        # A plain (NOT cached) session: sheet data must always be fresh.
        self._session = session or requests.Session()
        self._timeout = timeout
        # Sheety wraps rows in a key named after the sheet tab: GET .../prices -> {"prices": [...]}.
        # For PUT it expects the singular form instead: {"price": {...}}.
        self._sheet_key = self._endpoint.split("/")[-1]
        self._row_key = _singular(self._sheet_key)
        self.destination_data: list[dict] = []
        self.customer_data: list[dict] = []

    def get_destination_data(self) -> list[dict]:
        """Download every row of the prices sheet.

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
        body = {self._row_key: {"lowestPrice": new_price}}
        data = self._send("PUT", f"{self._endpoint}/{row_id}", json=body)

        saved_row = data.get(self._row_key) if isinstance(data, dict) else None
        if not isinstance(saved_row, dict) or saved_row.get("lowestPrice") != new_price:
            raise SheetyError(f"Sheety did not confirm the new price for row {row_id}.")
        logger.info("Sheet row %s updated: lowestPrice is now %s.", row_id, new_price)

    def get_customer_emails(self) -> list[dict]:
        """Download the registered customers from the "users" sheet (filled by the Google Form).

        Returns one dict per valid, unique email address:
            {"first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.com", "row_id": 2}
        Rows with a missing or invalid email are skipped. If the same email was submitted more
        than once, only its most recent row is kept. Customer details are never logged.
        """
        if not self._users_endpoint:
            raise SheetyError("SHEETY_USERS_ENDPOINT is not set, so customers can't be loaded.")

        data = self._send("GET", self._users_endpoint)
        users_key = self._users_endpoint.split("/")[-1]       # e.g. "users"
        rows = data.get(users_key) if isinstance(data, dict) else None
        if not isinstance(rows, list):
            raise SheetyError(f"Unexpected reply from Sheety: no '{users_key}' list in the response.")

        customers_by_email: dict[str, dict] = {}
        invalid = duplicates = 0
        for row in rows:
            if not isinstance(row, dict):
                invalid += 1
                continue
            email_column = _find_column(row, "email")
            first_column = _find_column(row, "first")
            last_column = _find_column(row, "last")

            email = str(row.get(email_column) or "").strip() if email_column else ""
            if not EMAIL_PATTERN.fullmatch(email):
                invalid += 1
                continue

            key = email.lower()               # "Ada@Example.com" and "ada@example.com" are the same inbox
            if key in customers_by_email:
                duplicates += 1               # a later submission replaces the earlier one
            customers_by_email[key] = {
                "first_name": str(row.get(first_column) or "").strip() if first_column else "",
                "last_name": str(row.get(last_column) or "").strip() if last_column else "",
                "email": email,
                "row_id": row.get("id"),
            }

        self.customer_data = list(customers_by_email.values())
        logger.info("Customers: %d valid, %d skipped (missing/invalid email), %d duplicate(s) removed.",
                    len(self.customer_data), invalid, duplicates)
        return self.customer_data

    def _send(self, method: str, url: str, json: dict | None = None) -> dict:
        """Send one request to Sheety and return the JSON reply, or raise SheetyError."""
        try:
            response = self._session.request(method, url, json=json, auth=self._auth, timeout=self._timeout)
        except requests.RequestException as error:
            raise SheetyError(f"Could not reach Sheety ({type(error).__name__}).") from None

        try:
            data = response.json()
        except ValueError:
            data = None
        # Sheety explains most problems in an "errors" list - include it in our message.
        detail = ""
        if isinstance(data, dict) and data.get("errors"):
            detail = f" Sheety says: {data['errors']}"

        if response.status_code in (401, 403):
            raise SheetyError(f"Sheety refused access to {method} (HTTP {response.status_code}). "
                              f"Check SHEETY_USERNAME / SHEETY_PASSWORD and that {method} is enabled in Sheety.{detail}")
        if not 200 <= response.status_code < 300:
            raise SheetyError(f"Sheety {method} failed (HTTP {response.status_code}).{detail}")
        if data is None:
            raise SheetyError(f"Sheety {method} returned a reply that isn't JSON.")
        return data
