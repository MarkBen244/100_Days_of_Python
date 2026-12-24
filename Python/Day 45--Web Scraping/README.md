# Day 45: Web Scraping — 100 Movies

This project uses `requests` and BeautifulSoup to scrape movie titles from an archived Empire magazine list and save them to `movies.txt`.

## What the script does

1. Fetches the page snapshot from the Internet Archive.
2. Parses the HTML and finds the movie title headings (`h3.title`).
3. Reverses the scraped titles to put them in the list's intended order.
4. Writes one title per line to `movies.txt` in the current working directory.

The script currently writes titles only; it does not add numbering.

## Requirements

- Python 3
- `requests`
- `beautifulsoup4`

Install the packages with:

```bash
python -m pip install requests beautifulsoup4
```

## Run

From this directory, run:

```bash
python main.py
```

This creates or replaces `movies.txt` in the directory from which the command is run.

## Source page

The script uses a fixed Internet Archive snapshot so the page structure and results stay aligned with the lesson:

```text
https://web.archive.org/web/20200518073855/https://www.empireonline.com/movies/features/best-movies-2/
```
