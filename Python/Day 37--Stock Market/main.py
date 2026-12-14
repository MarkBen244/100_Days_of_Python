import os
from pathlib import Path

import requests
from dotenv import load_dotenv
from twilio.rest import Client

load_dotenv(Path(__file__).with_name(".env"))

STOCK_NAME = "TSLA"
COMPANY_NAME = "Tesla Inc"

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")

STOCK_ENDPOINT = "https://www.alphavantage.co/query"
NEWS_ENDPOINT = "https://newsapi.org/v2/everything"

STOCK_API_KEY = os.getenv("STOCK_API_KEY")
NEWS_API_KEY = os.getenv("NEWS_API_KEY")

# STEP 1: Use https://www.alphavantage.co/documentation/#daily
# When stock price increase/decreases by 5% between yesterday and the day before yesterday then print("Get News").

stock_params = {"function": "TIME_SERIES_DAILY",
                "symbol": STOCK_NAME,
                "apikey": STOCK_API_KEY}

response = requests.get(STOCK_ENDPOINT, params=stock_params)
data = response.json()["Time Series (Daily)"]
data_list = [value for (key, value) in data.items()]
yesterday_data = data_list[0]
yesterdays_closing_price = yesterday_data["4. close"]
print(yesterdays_closing_price)

day_before_yesterday_data = data_list[1]
day_before_yesterday_closing_price = day_before_yesterday_data["4. close"]
print(day_before_yesterday_closing_price)

difererence = abs(float(yesterdays_closing_price) -
                  float(day_before_yesterday_closing_price))

diff_percent = (difererence/float(yesterdays_closing_price)) * 100


if diff_percent > 4:
    news_params = {"apiKey": NEWS_API_KEY,
                   "q": COMPANY_NAME,
                   }
    news_response = requests.get(NEWS_ENDPOINT, params=news_params)
    articles = news_response.json()["articles"]

three_articles = articles[:3]
# STEP 3: Use twilio.com/docs/sms/quickstart/python
# to send a separate message with each article's title and description to your phone number.

# TODO 8. - Create a new list of the first 3 article's headline and description using list comprehension.
formatted_articles = [
    f"Headline: {article["title"]}. \nBrief: {article["description"]}" for article in three_articles]
# TODO 9. - Send each article as a separate message via Twilio.

account_sid = TWILIO_ACCOUNT_SID
auth_token = TWILIO_AUTH_TOKEN
client = Client(account_sid, auth_token)

for article in formatted_articles:
    message = client.messages.create(
        to=os.getenv("TWILIO_TO_NUMBER"),
        from_=os.getenv("TWILIO_FROM_NUMBER"),
        body=article,
    )


# Optional TODO: Format the message like this:
"""
TSLA: 🔺2%
Headline: Were Hedge Funds Right About Piling Into Tesla Inc. (TSLA)?. 
Brief: We at Insider Monkey have gone over 821 13F filings that hedge funds and prominent investors are required to file with the SEC The 13F filings show the funds' and investors' portfolio positions as of March 31st, near the height of the coronavirus market crash.
or
"TSLA: 🔻5%
Headline: Were Hedge Funds Right About Piling Into Tesla Inc. (TSLA)?. 
Brief: We at Insider Monkey have gone over 821 13F filings that hedge funds and prominent investors are required to file with the SEC The 13F filings show the funds' and investors' portfolio positions as of March 31st, near the height of the coronavirus market crash.
"""
# Download the helper library from https://www.twilio.com/docs/python/install
