import requests
from datetime import datetime
import smtplib
import time
import os
from pathlib import Path

from dotenv import load_dotenv

MY_LAT = 47.533340
MY_LONG = 21.625210

load_dotenv(Path(__file__).with_name(".env"))

MY_EMAIL = os.getenv("MY_EMAIL")
MY_PASSWORD = os.getenv("MY_PASSWORD")

if not all((MY_EMAIL, MY_PASSWORD)):
    raise RuntimeError("Set MY_EMAIL and MY_PASSWORD in Day 34--Space Station Locator/.env")


def is_iss_overhead():
    response = requests.get(url="http://api.open-notify.org/iss-now.json")
    response.raise_for_status()
    data = response.json()

    iss_latitude = float(data["iss_position"]["latitude"])
    iss_longitude = float(data["iss_position"]["longitude"])

    # Your position is within +5 or -5 degrees of the ISS position.
    if (MY_LAT-5 <= iss_latitude <= MY_LAT+5) and (MY_LONG-5 <= iss_longitude <= MY_LONG+5):
        return True


def is_night():
    parameters = {
        "lat": MY_LAT,
        "lng": MY_LONG,
        "formatted": 0,
    }

    response = requests.get(
        "https://api.sunrise-sunset.org/json", params=parameters)
    response.raise_for_status()
    data = response.json()
    sunrise = int(data["results"]["sunrise"].split("T")[1].split(":")[0])
    sunset = int(data["results"]["sunset"].split("T")[1].split(":")[0])

    time_now = datetime.now().hour

    if time_now >= sunset or time_now <= sunrise:
        return True


while True:
    time.sleep(60)
    if is_iss_overhead() and is_night():
        with smtplib.SMTP("smtp.gmail.com", 587) as connection:
            connection.starttls()

            connection.login(MY_EMAIL, MY_PASSWORD)

            connection.sendmail(
                from_addr=MY_EMAIL,
                to_addrs="markfresh244@gmail.com",
                msg="Subject: Look UP!!\n\nThis International Space Station is above you"
            )
