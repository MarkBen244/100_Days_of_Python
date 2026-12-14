# Workout Tracker

## About the Project

This Python script logs workouts to a Google Sheet from a plain-English description. You type something like `ran 5km and swam for 30 minutes`, and the script works out each exercise's duration and calories burned, then adds a row for each one to your sheet.

The project practises sending POST requests with JSON bodies, using natural-language APIs, writing to Google Sheets through Sheety, and keeping API keys out of the source code with a `.env` file.

## How It Works

1. `main.py` asks which exercises you did.
2. It sends your text, along with your gender, weight, height and age, to the 100 Days of Python exercise API (a Nutritionix-style natural-language endpoint).
3. The API returns each exercise it recognised, with its name, duration in minutes and calories burned.
4. For each exercise, the script sends a POST request to your Sheety endpoint. Sheety adds a row to the Google Sheet with the date, time, exercise, duration and calories.
5. The Sheety response for each row is printed to the terminal.

The personal stats (`GENDER`, `WEIGHT_KG`, `HEIGHT_CM`, `AGE`) are set at the top of `main.py`. Change them to match your own, because they affect the calorie calculation.

## Requirements

- Python 3.12 or newer
- An app ID and API key for the exercise API
- A Google Sheet named `My Workouts` with a `workouts` tab and the columns `Date`, `Time`, `Exercise`, `Duration`, `Calories`
- A Sheety project connected to that sheet, with **POST** enabled
- The Python packages `requests` and `python-dotenv`

Install the packages:

```bash
pip install requests python-dotenv
```

## Credentials

Keys are loaded from a `.env` file in this folder. It is listed in `.gitignore`, so it is never committed. Create it with:

```text
NT_APP_ID=your_app_id
NT_API_KEY=your_api_key
SHEET_ENDPOINT=https://api.sheety.co/<your_project_id>/myWorkouts/workouts
# Optional: only needed if Bearer authentication is turned on in Sheety
SHEETY_TOKEN=
```

If `SHEETY_TOKEN` is empty, the script sends requests to Sheety without an `Authorization` header.

## How to Run

```bash
python main.py
```

Then describe your workout when prompted:

```text
Tell me which exercises you did: swam for 2 hours
```

## Troubleshooting

- **`"The caller does not have permission"`**: Sheety can't edit your Google Sheet. Make sure the sheet belongs to (or is shared with Editor access to) the same Google account you use for Sheety, then sign out of Sheety and sign back in, granting access to Google Sheets.
- **`KeyError` for `NT_APP_ID` or similar**: the `.env` file is missing or a key isn't set.
- **`HTTPError` from the exercise API**: check that your app ID and API key are correct.

## Project Structure

```text
Day 39--Workout Tracker/
├── .env          (not committed)
├── main.py
└── README.md
```

## What I Learned

- Sending POST requests with JSON bodies and custom headers
- Using a natural-language API to turn text into structured data
- Writing rows to Google Sheets through Sheety
- Formatting dates and times with `datetime`
- Loading secrets from a `.env` file with `python-dotenv`
