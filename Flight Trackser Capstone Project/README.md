# Flight Deal Finder ✈️ (100 Days of Python – Day 39 Capstone)

Checks return-flight prices from **Budapest (BUD)** to the destinations in a Google Sheet. When a flight is cheaper than the sheet's **Lowest Price**, it sends an SMS through Twilio and saves the new, lower price to the sheet.

## How it works

1. **DataManager** reads every row from the Google Sheet through the Sheety API.
2. **FlightSearch** asks SerpAPI's Google Flights engine for a return trip, leaving **tomorrow** and coming back **7 days later**. It makes one search per destination.
3. **find_cheapest_flight()** merges `best_flights` and `other_flights`, ignores results with a missing or invalid price, and returns a **FlightData** object. The price is `"N/A"` if nothing usable was found.
4. The cheapest price is compared with the row's original `lowestPrice`. Only a price that is **strictly lower** counts as a deal.
5. For a deal, the full details go to the terminal and `flight_deals.log`. Then **NotificationManager** sends the SMS. **Only if Twilio accepts the SMS** is the row's `lowestPrice` updated. If the SMS fails, the next run finds the deal again and retries.

| File | Responsibility |
|---|---|
| `main.py` | Settings, logging, caching, date calculation, main loop |
| `data_manager.py` | Reading and updating the Google Sheet (Sheety, Basic Auth) |
| `flight_search.py` | SerpAPI Google Flights requests |
| `flight_data.py` | `FlightData` class and `find_cheapest_flight()` |
| `notification_manager.py` | Twilio SMS (trial template or full details) |
| `tests/` | Automated tests that use fake responses and never call real APIs |

## Setup (Windows)

```powershell
cd "Flight Trackser Capstone Project"
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env      # then fill in your own values
```

### Google Sheet

The tab named **sheet1** needs these headers in row 1, and one destination per row below them:

| City | IATA Code | Lowest Price |
|---|---|---|
| Paris | CDG | 200 |

- **IATA Code:** a 3-letter airport code in capitals, e.g. `CDG` or `LIS`. Rows with a blank or invalid code are skipped with a warning.
- **Lowest Price:** a plain number in EUR, with no `€` sign.
- In your Sheety project, **GET** and **PUT** must be enabled, with **Basic Authentication**.

### `.env` settings

See `.env.example` for the full list. Phone numbers must be in E.164 format (`+` then the country code, no spaces).

| Setting | Meaning |
|---|---|
| `TWILIO_TRIAL_MODE` | `true` (the default) sends a Twilio trial template SMS. `false` sends the full deal details and needs an upgraded account. |
| `TWILIO_TRIAL_TEMPLATE` | Which trial template to send. Default: `sms_account_alerts`. |

## Running

```powershell
.venv\Scripts\python.exe main.py --dry-run   # searches only: no SMS, no sheet updates
.venv\Scripts\python.exe main.py             # real run: may send an SMS and update the sheet
```

Exit codes: `0` = all good, `1` = the sheet couldn't be loaded, `2` = finished, but at least one destination had an error. Errors are listed in `flight_deals.log`.

## ⚠️ Twilio trial accounts

Trial accounts **can't send custom text**: Twilio rejects it with error 572006. They can only send predefined templates, and they must use your assigned trial number as the sender. So in trial mode:

- The SMS is Twilio's fixed template. The `sms_account_alerts` text reads *"Alert: Your account balance is below $100. Please deposit funds…"*. That wording **has nothing to do with flights**. It simply means "a deal was found, check the log".
- The **full deal details** (price, from, to, outbound and return dates) are in the terminal output and `flight_deals.log`.
- Trial accounts expire 30 days after sign-up.
- After upgrading Twilio, set `TWILIO_TRIAL_MODE=false` to get the full message:

```
FLIGHT DEAL ALERT!
A return flight has been found for EUR 155.
From: BUD
To: CDG
Outbound: 2026-12-09
Return: 2026-12-16
Book your flight while the deal is available!
```

## Tests

```powershell
.venv\Scripts\python.exe -m unittest -v
```

These 44 tests use fake (mocked) responses. They never use SerpAPI searches, send SMS or touch the sheet.

## API usage and caching

- Each run uses **one SerpAPI search per destination**. With 3 destinations and the free plan's 250 searches a month, a daily run uses about 90.
- Flight searches are cached in `flight_cache.sqlite` for 1 hour, so re-running within the hour costs nothing. The API key is stripped from the cache. Sheety requests are **never** cached, so the sheet data is always fresh.

## Scheduling with Windows Task Scheduler

1. Open **Task Scheduler**, then choose **Create Basic Task…**, give it a name and pick a trigger (e.g. Daily, 08:00).
2. Action: **Start a program**.
   - Program/script: the full path to `.venv\Scripts\python.exe` inside this folder
   - Add arguments: `main.py`
   - Start in: the full path of this project folder
3. Finish, then right-click the task and choose **Run** once to test it. Check `flight_deals.log` for the result.

## Limitations

- Each search covers **one date pair** (tomorrow → 7 days later). It doesn't scan every date in the next six months. That was a deliberate choice to save searches.
- Prices come from Google Flights through SerpAPI and can change before you book.
- The full-details SMS (`TWILIO_TRIAL_MODE=false`) has only been tested with fake Twilio responses, because a trial account can't send it.
- WhatsApp isn't implemented, because it wasn't needed.
