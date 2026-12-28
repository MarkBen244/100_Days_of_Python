# 🎵 Day 46: Top 100 Songs Playlist

## 📌 About the Project

This project is a musical time machine. It scrapes the top 100 songs for a chosen date and builds a private YouTube Music playlist from them.

The chart comes from [Bakeboard Hot 100](https://appbrewery.github.io/bakeboard-hot-100/), a practice site made for the course.

## ⚙️ How It Works

1. Checks that `browser.json` exists, and prints setup instructions if it doesn't.
2. Downloads the chart page for the chosen date with `requests`.
3. Finds the song titles (`h3.chart-entry__title`) with BeautifulSoup.
4. Looks for a playlist named `<date> Billboard 100` in your library, and creates a private one if there isn't one.
5. Searches YouTube Music for each title and adds the first result to the playlist.

If a song can't be found or added, the script prints the reason and moves on to the next one.

## 🧰 Requirements

- Python 3.10 or newer
- A YouTube Music account
- `requests`, `beautifulsoup4` and `ytmusicapi`

```bash
python -m pip install requests beautifulsoup4 ytmusicapi
```

## 🔐 Connecting YouTube Music

The script signs in with request headers copied from your browser:

1. Open [YouTube Music](https://music.youtube.com) in Firefox and sign in.
2. Open the developer tools (`F12`), go to the **Network** tab and filter by `browse`.
3. Click around the site until a `POST` request appears, then right-click it and choose **Copy Value > Copy Request Headers**.
4. In this folder, run `ytmusicapi browser`, paste the headers and follow the prompt to finish.

This creates `browser.json`. The [ytmusicapi guide](https://ytmusicapi.readthedocs.io/en/stable/setup/browser.html) has more detail.

> ⚠️ **Never share or commit `browser.json`.** It contains the cookies for your signed-in Google session. The root `.gitignore` excludes it. If it ever leaks, sign out of that browser session and create a new file.

## ▶️ How to Run

Run the script from this folder, because it looks for `browser.json` in the current directory:

```bash
python main.py
```

To use a different chart, change `date` in `main.py` (format `YYYY-MM-DD`), or uncomment the `input()` line to be asked each time.

## 📝 Good to Know

- Songs are searched by title only, so a different artist's song with the same name may sometimes be added.
- If the playlist already exists, the script reuses it and still tries to add every song.

## 📂 Project Structure

```text
Day 46 --Top 100 Songs/
├── main.py
├── README.md
└── browser.json  # created by you; ignored by Git
```

## 🎓 What I Learned

- Scraping a list of items with CSS selectors
- Signing in to a service with browser headers
- Creating and filling a playlist from Python
- Handling errors so one failed song doesn't stop the script
- Keeping login details out of Git
