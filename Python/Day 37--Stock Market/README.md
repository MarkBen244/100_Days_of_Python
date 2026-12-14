# Stock Market News Alert

## About the Project

This Python script tracks Tesla (TSLA) stock and sends SMS messages with recent news articles through Twilio when its daily closing price changes significantly.

The project practises using stock and news APIs, processing JSON data, calculating percentage changes, and sending SMS messages.

## How It Works

`main.py` gets the latest two daily closing prices for TSLA from Alpha Vantage and calculates their percentage difference. If the calculated change is greater than `4%`, it requests Tesla news from NewsAPI, formats up to three articles, and sends each one as a separate SMS through Twilio.

The script currently uses the most recent price entries returned by Alpha Vantage. It compares the absolute difference against yesterday's closing price. Although the comment in the code mentions a `5%` change, the active condition is `diff_percent > 4`.

## Requirements

- Python 3.12 or newer
- An Alpha Vantage API key
- A NewsAPI API key
- A Twilio account SID and auth token
- A Twilio phone number with SMS capability
- The Python packages `requests`, `twilio` and `python-dotenv`

Install the packages from this folder:

```bash
pip install requests twilio python-dotenv
```

## Credentials

`main.py` loads its API keys and the Twilio sender and recipient phone numbers from a `.env` file in this folder, using `python-dotenv`. The `.env` file is listed in `.gitignore`, so it is never committed.

Copy `.env.example` to `.env` and fill in your own values:

```text
STOCK_API_KEY=your_alpha_vantage_api_key
NEWS_API_KEY=your_newsapi_api_key
TWILIO_ACCOUNT_SID=your_twilio_account_sid
TWILIO_AUTH_TOKEN=your_twilio_auth_token
TWILIO_TO_NUMBER=your_verified_phone_number
TWILIO_FROM_NUMBER=your_twilio_phone_number
```

## How to Run

From this folder, run:

```bash
python main.py
```

The script needs an internet connection and valid API credentials. The stock change must pass the threshold before the news request and SMS steps run. Twilio must also allow the destination number to receive messages; trial accounts may have recipient restrictions.

## Project Structure

```text
Day 37--Stock Market/
├── .env          (not committed)
├── .env.example
├── main.py
└── README.md
```

## What I Learned

- Making HTTP requests with `requests`
- Passing parameters to API endpoints
- Reading stock prices and news from JSON responses
- Calculating percentage changes between closing prices
- Sending SMS messages with Twilio
- Loading secrets from a `.env` file with `python-dotenv`
