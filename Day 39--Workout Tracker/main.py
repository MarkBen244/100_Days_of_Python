import os
from datetime import datetime

import requests
from dotenv import load_dotenv

# Load keys from the .env file that sits next to this script
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

GENDER = "male"
WEIGHT_KG = 70
HEIGHT_CM = 180
AGE = 22

APP_ID = os.environ["NT_APP_ID"]
API_KEY = os.environ["NT_API_KEY"]
SHEET_ENDPOINT = os.environ["SHEET_ENDPOINT"]
SHEETY_TOKEN = os.environ.get("SHEETY_TOKEN")

EXERCISE_ENDPOINT = "https://app.100daysofpython.dev/v1/nutrition/natural/exercise"

# ---------------- Step 1: Get exercise stats ---------------- #
exercise_text = input("Tell me which exercises you did: ")

headers = {
    "x-app-id": APP_ID,
    "x-app-key": API_KEY,
}

parameters = {
    "query": exercise_text,
    "gender": GENDER,
    "weight_kg": WEIGHT_KG,
    "height_cm": HEIGHT_CM,
    "age": AGE,
}

response = requests.post(EXERCISE_ENDPOINT, json=parameters, headers=headers)
response.raise_for_status()
result = response.json()

# ---------------- Step 2: Save each exercise to Google Sheets ---------------- #
today_date = datetime.now().strftime("%d/%m/%Y")
now_time = datetime.now().strftime("%X")

# Only send the Authorization header if a Sheety token is set in .env
sheet_headers = {"Authorization": f"Bearer {SHEETY_TOKEN}"} if SHEETY_TOKEN else {}

for exercise in result["exercises"]:
    sheet_inputs = {
        "workout": {
            "date": today_date,
            "time": now_time,
            "exercise": exercise["name"].title(),
            "duration": exercise["duration_min"],
            "calories": exercise["nf_calories"],
        }
    }

    sheet_response = requests.post(SHEET_ENDPOINT, json=sheet_inputs, headers=sheet_headers)
    print(sheet_response.text)
