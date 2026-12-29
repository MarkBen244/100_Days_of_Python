# 📸 Day 52: Automate Instagram Followers

## 📌 About the Project

This project uses Selenium to log in to an Instagram-style website, open the followers of a chosen account and follow them one by one. The idea is that people who follow a similar account may be interested in yours too.

The website is [Share a Naan](https://app.100daysofpython.dev/services/share-a-naan/), a practice site made for the course, so no real Instagram accounts are followed.

The bot is written as a class, `InstaFollower`, with one method for each part of the job.

## ⚙️ How It Works

### `login()`: signing in

1. Enters the email and password from the `.env` file and submits the form.
2. Closes the "save login" and "notifications" pop-ups.

### `find_followers()`: loading the followers

1. Opens the page of the account set in `SIMILAR_ACCOUNT`.
2. Scrolls the followers list to the bottom 10 times, pausing for a second each time so that more followers can load.

### `follow()`: following them

1. Finds every button in the followers list and clicks them one at a time, with a second between clicks.
2. If an "Unfollow?" dialog gets in the way, which means the account is already followed, it clicks **Cancel** and moves on.

## 🧰 Requirements

- Python 3.10 or newer
- Microsoft Edge
- An account on the practice site
- `selenium` and `python-dotenv`

```bash
python -m pip install selenium python-dotenv
```

## 🔧 First-Time Setup

1. Copy `.env.example` to a new file named `.env` in this folder.
2. Fill in the login details of your practice account:

   ```text
   ACCOUNT_EMAIL=you@example.com
   ACCOUNT_PASSWORD=your_password
   ```

3. To use a different account's followers, change `SIMILAR_ACCOUNT` in `main.py`.

Git ignores `.env`, so your login details stay on your computer.

## ▶️ How to Run

From this folder, run:

```bash
python main.py
```

The script doesn't print anything. You can watch it work in the Edge window, which stays open when it finishes.

## 📝 Good to Know

- **`KeyError: 'ACCOUNT_EMAIL'`:** the `.env` file is missing, or the name inside it is spelled differently.
- **`NoSuchElementException` during login:** the script clicks the pop-ups without waiting for them. If the page loads slowly, add a short `time.sleep()` before each pop-up step.
- **`NoSuchElementException` after login:** the script looks for the followers list by its class, `followers-scroll`. Inspect the page to check that the class is still the same.
- **More or fewer followers:** change the number in `range(10)` to scroll further or stop sooner.
- **Real Instagram:** this script is only for the practice site. Instagram restricts automated following and may suspend accounts that do it.

## 📂 Project Structure

```text
Day 52--Automate Instagram Foloowers/
├── main.py
├── .env.example
├── .env              (you create this, not committed)
└── README.md
```

## 🎓 What I Learned

- Scrolling inside a single element by running JavaScript with `execute_script()`
- Loading more items from a list that only shows a few at a time
- Handling a blocked click by catching `ElementClickInterceptedException`
- Closing pop-ups that appear after logging in
- Keeping login details out of the code with a `.env` file
