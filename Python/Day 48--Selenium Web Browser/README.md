# 🌐 Day 48: Selenium Web Browser

## 📌 About the Project

This project is an introduction to Selenium, a library that lets Python control a real web browser. It has two short practice scripts:

| Script | Browser | What it does |
| --- | --- | --- |
| `main.py` | Chrome | Opens [python.org](https://www.python.org/) and prints the text of its top menu |
| `main2.py` | Edge | Opens [Wikipedia](https://en.wikipedia.org/wiki/Main_Page) and searches for "python" |

## ⚙️ How It Works

### `main.py`: reading from a page

1. Opens python.org in Chrome.
2. Finds the first element with the class `menu`, which is the bar of links at the top of the page.
3. Prints its text and closes the browser with `driver.quit()`.

### `main2.py`: typing into a page

1. Opens Wikipedia's main page in Edge.
2. Finds the search box by its ID, `searchInput`.
3. Types `python` and presses Enter, which opens the [Python](https://en.wikipedia.org/wiki/Python) page.
4. Leaves the browser open, because of the `detach` option.

## 🧰 Requirements

- Python 3.10 or newer
- Google Chrome (for `main.py`) and Microsoft Edge (for `main2.py`)
- `selenium`

```bash
python -m pip install selenium
```

There's no need to download a browser driver yourself. Selenium finds or downloads the right one the first time you run a script.

## ▶️ How to Run

From this folder, run either script:

```bash
python main.py
python main2.py
```

Example output from `main.py`:

```text
Python
PSF
Docs
PyPI
Jobs
Community
```

`main2.py` doesn't print anything; the result appears in the browser window.

## 📝 Good to Know

- In a narrow window, Wikipedia hides its search box behind an icon, and `main2.py` stops with `ElementNotInteractableException`. To fix this, maximise the window with `driver.maximize_window()` after creating the driver, or uncomment the two `search_button` lines to click the icon first.
- Both scripts depend on the current layout of the websites, so they may need new selectors if the pages change.
- The commented-out code shows other ways to find elements: by name, XPath and link text.

## 📂 Project Structure

```text
Day 48--Selenium Web Browser/
├── main.py
├── main2.py
└── README.md
```

## 🎓 What I Learned

- Opening and controlling Chrome and Edge from Python
- Finding elements by class name, ID, name, XPath and link text
- Reading text from a page that is open in a browser
- Typing into a search box and pressing Enter with `Keys`
- Keeping the browser open with `detach`, or closing it with `driver.quit()`
