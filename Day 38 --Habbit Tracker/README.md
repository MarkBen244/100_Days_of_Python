# 🚴 Habit Tracker

## 📌 About the Project

This project records a daily cycling distance in a Pixela graph. It uses Pixela's API to store the distance as a pixel, creating a visual record of the habit over time.

## ⚙️ How It Works

`main.py` builds a Pixela pixel request for the `graph1` graph. The current example records `15` kilometers for November 27, 2026, then prints the HTTP response from the request.

The script expects the Pixela user and graph to exist already. The code for creating the user and graph is included in `main.py`, but those requests are commented out. Create them once before posting a pixel, or use an existing user and graph with matching settings.

## 🧰 Requirements

- Python 3
- A Pixela account, user token, and graph
- The `requests` package

Install the dependency from this folder:

```bash
pip install requests
```

## 🔐 Credentials

The Pixela username is set in `main.py`. The token is stored in a local `token.txt` file beside `main.py`. Create this file and put only your Pixela token in it. The repository's root `.gitignore` excludes this file, so it will not be pushed to GitHub. Keep it private.

## ▶️ How to Run

From this folder, run:

```bash
python main.py
```

The script needs an internet connection and a valid Pixela token. The graph must belong to the configured user and accept a floating-point quantity measured in kilometers.

## 📂 Project Structure

```text
Day38 --Habbit Tracker/
├── main.py
├── README.md
└── token.txt  # local secret file; ignored by Git
```

## 🎓 What I Learned

- Sending POST requests with `requests`
- Passing JSON data to an API
- Authenticating API requests with a request header
- Formatting dates for an API
- Recording habit data in a visual graph
