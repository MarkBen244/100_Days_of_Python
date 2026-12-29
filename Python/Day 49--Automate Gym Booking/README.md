# 🏋️ Day 49: Automate Gym Booking

## 📌 About the Project

This project uses Selenium to log in to a gym website and book every Tuesday and Thursday 6:00 PM class. If a class is full, it joins the waitlist instead. It then opens the My Bookings page to check that every booking was saved.

The website is [Snack & Lift](https://appbrewery.github.io/gym/), a practice gym site made for the course, so no real classes are booked.

## ⚙️ How It Works

1. Opens the gym website in Chrome, using a separate profile saved in a `chrome_profile` folder.
2. Logs in with the email and password set at the top of `main.py`.
3. Waits for the schedule to load and goes through every class card.
4. For each Tuesday or Thursday class at 6:00 PM, it acts on the text of the button:

   | Button text | What the script does |
   | --- | --- |
   | `Book Class` | Books the class |
   | `Join Waitlist` | Joins the waitlist |
   | `Booked` or `Waitlisted` | Leaves it alone and counts it as already done |

5. Opens the My Bookings page and counts the Tuesday and Thursday 6:00 PM classes listed there.
6. Compares the two totals and prints whether they match.

## 🧰 Requirements

- Python 3.10 or newer
- Google Chrome
- `selenium`

```bash
python -m pip install selenium
```

## 🔧 First-Time Setup

The gym site stores accounts inside the browser, so the account has to be created in the Chrome window that the script opens. An account made in your everyday Chrome won't work.

1. Set `ACCOUNT_EMAIL` and `ACCOUNT_PASSWORD` in `main.py`. Use made-up details, not a password you use anywhere else.
2. Run the script once. The login fails because the account doesn't exist yet, but the Chrome window stays open.
3. In that window, register an account with the same email and password.
4. Quit Chrome completely, then run the script again.

## ▶️ How to Run

From this folder, run:

```bash
python main.py
```

Example output (the classes will vary):

```text
✓ Successfully booked: Spin Class on Tue, Jan 5
✓ Joined waitlist for: Yoga Class on Thu, Jan 7

--- Total Tuesday/Thursday 6pm classes: 2 ---

--- VERIFYING ON MY BOOKINGS PAGE ---
  ✓ Verified: Spin Class
  ✓ Verified: Yoga Class

--- VERIFICATION RESULT ---
Expected: 2 bookings
Found: 2 bookings
✅ SUCCESS: All bookings verified!
```

## 📝 Good to Know

- **`SessionNotCreatedException`:** Chrome is still open from the last run. Quit that window before running the script again.
- **`TimeoutException`:** each wait lasts up to 2 seconds. If the page loads slowly, increase the number in `WebDriverWait(driver, 2)`. It also appears when the login fails.
- The script can be run more than once. Classes that are already booked or waitlisted aren't booked again.
- Always run the script from this folder. `chrome_profile` is created in the folder you run it from, so running it elsewhere starts a new profile without your account.
- Don't commit `chrome_profile`. It holds browser data, including the practice account.
- To book other classes, change the days and the time in both the booking loop and the verification loop.

## 📂 Project Structure

```text
Day 49--Automate Gym Booking/
├── main.py
├── README.md
└── chrome_profile/   (created on the first run)
```

## 🎓 What I Learned

- Logging in to a website automatically
- Waiting for elements with `WebDriverWait` and expected conditions instead of fixed pauses
- Finding elements by partial IDs with CSS selectors, and moving up to a parent element with XPath
- Keeping browser data between runs with a Chrome profile
- Skipping cards that don't match by catching `NoSuchElementException`
- Checking the result on a second page instead of assuming the clicks worked
