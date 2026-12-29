# 🐦 Day 51: Automate X Tweets

## 📌 About the Project

This project uses Selenium to measure your internet speed and then post a complaint to your internet provider on X (formerly Twitter). The post compares the speed you got with the speed you pay for.

It is written as a class, `InternetSpeedTwitterBot`, with one method for each part of the job.

## ⚙️ How It Works

### `get_internet_speed()`: running the speed test

1. Opens [speedtest.net](https://www.speedtest.net/) in Chrome.
2. Clicks the **Go** button and waits 60 seconds for the test to finish.
3. Saves the download and upload speeds in `self.down` and `self.up`.

### `tweet_at_provider()`: posting the result

1. Opens the X login page and enters your email and password.
2. Types a message containing the measured and promised speeds.
3. Clicks the post button and closes the browser.

Example post:

```text
Hey Internet Provider, why is my internet speed 42.15down/6.30up when I pay for 150down/10up?
```

## 🧰 Requirements

- Python 3.10 or newer
- Google Chrome
- An X account
- `selenium`

```bash
python -m pip install selenium
```

## 🔧 First-Time Setup

The script needs these changes in `main.py` before it will run:

1. Replace the placeholders with your own details, inside quotes:

   ```python
   TWITTER_EMAIL = "you@example.com"
   TWITTER_PASSWORD = "your-password"
   ```

2. Remove the unused `driver_path` parameter, because the bot is created without one:

   ```python
   def __init__(self):
   ```

3. Set `PROMISED_DOWN` and `PROMISED_UP` to the speeds in your internet plan, in Mbps.

Don't commit `main.py` with your real password in it.

## ▶️ How to Run

From this folder, run:

```bash
python main.py
```

The script doesn't print anything. The result is the post on your X account.

## 📝 Good to Know

- **It posts for real, every time.** The script doesn't check whether your speed is below the promised speed. To see the speed test without posting, comment out `bot.tweet_at_provider()`.
- **X's rules:** X restricts automating its website with scripts and may suspend accounts that do it. Use a test account, not your main one.
- **`NoSuchElementException` on X:** the script uses long XPaths that depend on the exact page layout, and it expects the email and password boxes on the same page. If X has changed its login page or asks for extra verification, these steps need updating.
- **Cookie pop-up on Speedtest:** in some countries a pop-up covers the page. Uncomment the two `accept_button` lines to close it.
- **Slow connections:** if the test takes longer than 60 seconds, the speeds may be missing from the post. Increase the number in `time.sleep(60)`.

## 📂 Project Structure

```text
Day 51--Automate X tweets/
├── main.py
└── README.md
```

## 🎓 What I Learned

- Organising a Selenium bot as a class, with a method for each task
- Sharing results between methods with `self.down` and `self.up`
- Using data from one website on another
- Finding elements with CSS selectors and XPath
- Filling in a login form and submitting it with `Keys.ENTER`
