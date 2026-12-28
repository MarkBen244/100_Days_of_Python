# 🛒 Day 47: Amazon Price Tracker

## 📌 About the Project

This project scrapes the price of an Instant Pot from an Amazon-style product page and prints it as a number.

The page is a [practice copy of an Amazon listing](https://appbrewery.github.io/instant_pot/) made for the course, so the script doesn't contact Amazon itself.

## ⚙️ How It Works

1. Downloads the product page with `requests`.
2. Parses the HTML with BeautifulSoup.
3. Finds the first element with the class `a-offscreen`, which holds the full price as text (for example, `$99.99`).
4. Removes the dollar sign and converts the rest to a `float`.
5. Prints the price.

## 🧰 Requirements

- Python 3
- `requests` and `beautifulsoup4`

```bash
python -m pip install requests beautifulsoup4
```

## ▶️ How to Run

From this folder, run:

```bash
python main.py
```

Example output:

```text
99.99
```

## 📝 Good to Know

- The script checks the price once each time it runs. It doesn't save past prices or send alerts.
- It expects a price in dollars. A price without a `$`, or one with a thousands separator such as `$1,299.99`, will cause an error.
- The commented-out code in `main.py` is another way to get the price, by joining the whole-number and fraction parts.

## 📂 Project Structure

```text
Day 47--Amazon Price Tracker/
├── main.py
└── README.md
```

## 🎓 What I Learned

- Finding an element by its class with BeautifulSoup
- Cleaning scraped text and converting it to a number
- Getting the same value from a page in more than one way
