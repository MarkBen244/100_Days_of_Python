import requests
from datetime import datetime
from pathlib import Path

USERNAME = "bernardmark"
TOKEN_FILE = Path(__file__).with_name("token.txt")
if not TOKEN_FILE.exists():
    raise FileNotFoundError(
        f"Create {TOKEN_FILE.name} beside main.py and put your Pixela token in it."
    )
TOKEN = TOKEN_FILE.read_text(encoding="utf-8").strip()
if not TOKEN:
    raise ValueError(f"{TOKEN_FILE.name} is empty. Add your Pixela token to it.")
GRAPHS_ID = "graph1"

pixilla_endpoint = "https://pixe.la/v1/users"

user_params = {"token": TOKEN,
               "username": "bernardmark",
               "agreeTermsOfService": "yes",
               "notMinor": "yes",
               }
# response = requests.post(url=pixilla_endpoint, json=user_params)
# print(response.text)


graph_endpoint = f"{pixilla_endpoint}/{USERNAME}/graphs"

graph_config = {"id": GRAPHS_ID,
                "name": "Cycling Graph",
                "unit": "Km",
                "type": "float",
                "color": "kuro",
                }
headers = {"X-USER-TOKEN": TOKEN}
# response = requests.post(
#     url=graph_endpoint, json=graph_config, headers=headers)
# print(response.text)


pixel_endpoint = f"{pixilla_endpoint}/{USERNAME}/graphs/{GRAPHS_ID}"

today = datetime(year=2026, month=11, day=27)

pixel_data = {
    "date": today.strftime("%Y%m%d"),
    "quantity": "15"
}


responce = requests.post(url=pixel_endpoint, json=pixel_data, headers=headers)
print(responce)
