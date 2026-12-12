# Flight Deal Finder ✈️ (100 Days of Python – Day 39 Capstone, Parts 1 & 2)

Checks return-flight prices from **Budapest (BUD)** to the destinations in a Google Sheet. When a flight is cheaper than the sheet's **Lowest Price**, it:

1. sends **you** an SMS through Twilio,
2. emails every **registered customer** (people who signed up through a Google Form), and
3. saves the new, lower price to the sheet.

## How it works

1. **DataManager** reads the destinations from the `prices` tab of the Google Sheet through the Sheety API. It also reads the customers from the `users` tab, which the Google Form fills in.
2. **FlightSearch** asks SerpAPI's Google Flights engine for a return trip, leaving **tomorrow** and coming back **7 days later**:
   - first it searches for **direct flights only**;
   - only if there are none does it search again, **allowing stops**.
3. **find_cheapest_flight()** merges `best_flights` and `other_flights`, ignores results with a missing or invalid price, and returns a **FlightData** object. That object includes the number of **stops**. The price is `"N/A"` if nothing usable was found.
4. The price is compared with the row's original `lowestPrice`. Only a price that is **strictly lower** counts as a deal.
5. For a deal, the full details are written to the terminal and `flight_deals.log`. **NotificationManager** then sends the SMS and the customer emails.
6. The sheet's `lowestPrice` is updated if **at least one** alert was delivered (the SMS or an email). If nothing could be delivered, the sheet stays unchanged, so the next run tries again.

| File | Responsibility |
|---|---|
| `main.py` | Settings, logging, caching, dates, direct-then-indirect search, the main loop |
| `data_manager.py` | Google Sheet via Sheety: destinations, price updates, customers (`get_customer_emails()`) |
| `flight_search.py` | SerpAPI Google Flights requests (`check_flights(..., is_direct=True)`) |
| `flight_data.py` | `FlightData` class (now including `stops`) and `find_cheapest_flight()` |
| `notification_manager.py` | Twilio SMS (`send_sms()`) and Gmail SMTP email (`send_emails()`) |
| `tests/` | 79 automated tests that use fake responses and never call real services |

## Direct and indirect flights

SerpAPI has a documented `stops` filter: `1` means nonstop only, and `0` means any number of stops.

```
Getting direct flights to Paris...
Cheapest direct flight to Paris: EUR 211.

Getting direct flights to Rome...
No direct flight found to Rome. Looking for indirect flights...
Cheapest indirect flight to Rome: EUR 140, number of stops: 1.
```

- Stops are counted the course way: `len(flight["flights"]) - 1`. This was checked against real SerpAPI results.
- The count covers the **outbound journey only**. Getting the return journey's stops would cost one extra search per destination.
- **A failed search is not the same as "no flights".** If the direct search fails (network problem, API error), the app reports the error and does **not** fall back to the indirect search.
- **Trade-off:** if a direct flight exists, the app doesn't look at indirect ones, even if one of those is cheaper. That's how the course designed it.
- **Search usage:** 1 SerpAPI search per destination when a direct flight exists, 2 when it doesn't. With 3 destinations that's 3–6 searches per run, out of the free plan's 250 a month. Identical searches within an hour come from the cache and cost nothing.

## Setup (Windows)

```powershell
cd "Flight Tracker Capstone Project"
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env      # then fill in your own values
```

Packages (`requirements.txt`): `requests`, `requests-cache`, `python-dotenv` and `twilio`. Email uses Python's built-in `smtplib` and `email` modules, so it needs no extra package.

### 1. Prices sheet (`prices`)

| City | IATA Code | Lowest Price |
|---|---|---|
| Paris | CDG | 200 |

- **IATA Code:** a 3-letter airport code in capitals. Rows with a blank or invalid code are skipped with a warning.
- **Lowest Price:** a plain number in EUR, with no `€` sign.
- In Sheety, this sheet needs **GET** and **PUT** enabled, with **Basic Authentication**.

### 2. Google Form and the `users` sheet

1. In Google Drive, create a **Google Form** with three short-answer questions: first name, last name and email.
2. In the form's **Settings**, turn **Collect email addresses** off and **Limit to 1 response** off, so people can submit more than once.
3. On the **Responses** tab, choose **Link to Sheets** and select your existing Flight Deals spreadsheet. Google adds a new tab for the responses. Rename that tab to **`users`**. Your price tab is left untouched.
4. In your **Sheety** project, click **Sync** so it picks up the new tab. Enable **GET** on the `users` endpoint. POST isn't needed, because the form writes to the sheet directly and the app only reads it.
5. Put the endpoint in `.env` as `SHEETY_USERS_ENDPOINT` (`https://api.sheety.co/<id>/flightTracker/users`).

The column names come from your question wording, e.g. `whatIsYourFirstName?`. The app finds the columns by keyword (`first`, `last`, `email`), so you can reword the questions without changing any code.

**Customer data rules:**
- rows with a missing or invalid email are skipped
- if the same email was submitted more than once, only the newest row is used
- every customer gets their **own** email, so nobody sees anyone else's address
- names and email addresses are **never** written to the log
- the app never changes or deletes customer rows

### 3. Email (Gmail SMTP)

This uses the same `smtplib` approach as the Day 32/33 projects: connect to `smtp.gmail.com` on port `587`, call `starttls()`, then `login()`.

1. Turn on **2-Step Verification** for your Google account.
2. Go to **Google Account → Security → App passwords** and create one. It's 16 letters.
3. Put it in `.env` as `EMAIL_PASSWORD`. **Never use your normal Gmail password, and never put a password in your code.** Code is uploaded to GitHub, and `.env` isn't.

```env
SEND_EMAILS=false
EMAIL_PROVIDER=gmail
SMTP_ADDRESS=smtp.gmail.com
SMTP_PORT=587
EMAIL_ADDRESS=your-address@gmail.com
EMAIL_PASSWORD=your-app-password
```

The emails look like this. Direct and indirect flights get different wording:

```
Subject: Flight Deal Alert!

Hi Ada,

We found a flight deal to Barcelona!

From: BUD
To: BCN

Price: €176 (return trip)

Departure: 2026-12-13
Return: 2026-12-20

Flight type: Direct
Stops: 0 (outbound journey)

This flight takes you directly to your destination without any stopovers.

Happy travels!
```

For an indirect flight, the last lines read `Flight type: Indirect`, `Stops: 1 (outbound journey)` and *"This flight includes 1 stopover(s) on the way there."*

### `.env` settings

See `.env.example` for the full list.

| Setting | Meaning |
|---|---|
| `SHEETY_PRICES_ENDPOINT` | The prices sheet. The old name `SHEETY_ENDPOINT` is still accepted. |
| `SHEETY_USERS_ENDPOINT` | The form sign-ups. Leave it empty to skip customer emails. |
| `SEND_EMAILS` | `false` (the default) only logs an email preview. `true` sends real emails. |
| `TWILIO_TRIAL_MODE` | `true` (the default) sends a Twilio trial template SMS. `false` sends the full deal details and needs an upgraded account. |
| `TWILIO_TRIAL_TEMPLATE` | Which trial template to send. Default: `sms_account_alerts`. |

## Running

```powershell
.venv\Scripts\python.exe main.py --dry-run   # searches only: no SMS, no emails, no sheet updates
.venv\Scripts\python.exe main.py             # real run: SMS, emails (if SEND_EMAILS=true), sheet updates
```

Exit codes: `0` = all good, `1` = the sheet couldn't be loaded, `2` = finished, but something had an error (see `flight_deals.log`).

## Testing safely

```powershell
.venv\Scripts\python.exe -m unittest -v
```

The 79 tests use fake (mocked) responses. They never use SerpAPI searches, send SMS or email, or touch the sheet. They cover:
- direct, indirect and no-flight searches, plus search failures
- stop counts
- customer loading, invalid emails and duplicate emails
- email wording
- SMTP errors
- SMS, sheet updates, and the order in which alerts and updates happen

Safe order for trying it with real services:
1. `main.py --dry-run`: uses real searches, but sends nothing and changes nothing.
2. `main.py` with `SEND_EMAILS=false`: the SMS and sheet updates are real, and the emails are only previewed in the log.
3. **Enabling real emails:** first make sure the `users` sheet contains only people who agreed to receive alerts (e.g. just yourself). Then set `SEND_EMAILS=true` and run `main.py`.

## ⚠️ Twilio trial accounts

Trial accounts **can't send custom text** (Twilio error 572006). They can only send predefined templates, and they must use your assigned trial number as the sender. So in trial mode:

- The SMS is Twilio's fixed template. The `sms_account_alerts` text reads *"Alert: Your account balance is below $100…"*. That wording **has nothing to do with flights**. It just means "a deal was found, check the log".
- The **full deal details** are in the terminal output, `flight_deals.log` and the customer emails.
- Trial accounts expire 30 days after sign-up. After upgrading Twilio, set `TWILIO_TRIAL_MODE=false`.

## API usage and caching

Flight searches are cached in `flight_cache.sqlite` for 1 hour. The API key is stripped from the cache. Direct and indirect searches are cached separately. Sheety requests are **never** cached, so the sheet data is always fresh.

## Scheduling with Windows Task Scheduler

1. Open **Task Scheduler**, then choose **Create Basic Task…** and pick a trigger (e.g. Daily, 08:00).
2. Action: **Start a program**.
   - Program/script: the full path to `.venv\Scripts\python.exe` inside this folder
   - Add arguments: `main.py`
   - Start in: the full path of this project folder
3. Finish, then right-click the task and choose **Run** once to test it. Check `flight_deals.log` for the result.

## Limitations

- Each search covers **one date pair** (tomorrow → 7 days later).
- Stops are counted for the **outbound journey only**.
- Direct-first means a cheaper indirect flight is ignored whenever a direct flight exists.
- Prices come from Google Flights through SerpAPI and can change before you book.
- The full-details SMS (`TWILIO_TRIAL_MODE=false`) has only been tested with fake Twilio responses, because a trial account can't send it.

## Backup

The Part 1 code is saved in `backup_part1/`. That folder is git-ignored and only exists on your computer. Git commit `7d1f769` also contains it.
