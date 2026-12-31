# 🏠 Day 53: Data Entry Capstone Project

## 📌 About the Project

This project automates a data entry job. It scrapes rental listings in the San Francisco area with BeautifulSoup, then uses Selenium to enter each one into a Google Form, so nothing has to be copied by hand.

The listings come from a [practice copy of Zillow](https://appbrewery.github.io/Zillow-Clone/) made for the course, so the script doesn't scrape Zillow itself.

## ⚙️ How It Works

### Part 1: scraping the listings

1. Downloads the listings page with `requests` and parses it with BeautifulSoup.
2. Collects three lists: the prices, the links and the addresses.
3. Cleans the prices and addresses:

   | On the page | After cleaning |
   | --- | --- |
   | `$2,895+/mo` | `2895` |
   | `$2,798+ 1bd` | `2798` |
   | `Parkmerced \| 3711 19th Ave, San Francisco, CA` | `Parkmerced  3711 19th Ave, San Francisco, CA` |

### Part 2: filling in the form

1. Opens the Google Form in Microsoft Edge.
2. Types the address, price and link of a listing into the three questions.
3. Clicks **Submit**, then clicks the link to submit another response.
4. Repeats until every listing has been entered, pausing for 2 seconds after each click so the next page can load.
5. Closes the browser.

## 🧰 Requirements

- Python 3.10 or newer
- Microsoft Edge
- A Google account, to create your own form
- `requests`, `beautifulsoup4` and `selenium`

```bash
python -m pip install requests beautifulsoup4 selenium
```

## 🔧 First-Time Setup

The link in `main.py` points to my form, so create your own to receive the responses:

1. Create a [Google Form](https://docs.google.com/forms/) with three **short answer** questions in this order:
   1. What is the address of the property
   2. What is the price per month
   3. What is the link to the property
2. Make sure anyone with the link can respond without signing in.
3. Publish the form, copy its link and paste it into `main.py`:

   ```python
   google_form_link = "https://forms.gle/your-form"
   ```

## ▶️ How to Run

From this folder, run:

```bash
python main.py
```

The script doesn't print anything. You can watch it work in the Edge window, which closes when it finishes. The practice page currently has 44 listings, so expect it to take at least 3 minutes.

To see the results, open the **Responses** tab of your form. From there, you can also send them to a Google Sheet.

## 📝 Good to Know

- **It submits for real, every time.** Running the script again adds all the listings a second time. To try it with a few listings first, change `range(len(address))` to `range(3)`.
- **`NoSuchElementException`:** a page probably took longer than 2 seconds to load. Increase the number in the `time.sleep(2)` lines.
- **Changing the form:** the script finds each question by its position using long XPaths. If you add, remove or reorder questions, update the XPaths to match.
- **Empty lists:** if nothing is entered, the class names on the listings page may have changed. Inspect the page and update them in `main.py`.

## 📂 Project Structure

```text
Day 53--Data Entry Capstone Project/
├── main.py
└── README.md
```

## 🎓 What I Learned

- Combining BeautifulSoup and Selenium in one project, each for the part it does best
- Cleaning scraped text with `replace()` and `split()`
- Building lists from scraped elements with list comprehensions
- Filling in and submitting a form repeatedly with a loop
- Collecting data in a Google Form without typing it by hand
