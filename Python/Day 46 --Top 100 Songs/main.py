# from bs4 import BeautifulSoup
# import requests
# from ytmusicapi import YTMusic
# yt = YTMusic("D:/Documents/100Days of Python/Python/Day 46 --Top 100 Songs/browser.json")
# URL="https://appbrewery.github.io/bakeboard-hot-100"
# # chosen_year=input("What year would you like travel to ? Type the date in this format YYYY-MM-DD")
# year="2026-04-11"

# response=requests.get(URL,params=year)
# website_html=response.text

# soup=BeautifulSoup(website_html,"html.parser")

# songs = [tag.getText().strip() for tag in soup.select("h3.chart-entry__title")]

# playlists = yt.get_library_playlists()
# print(f"Found {len(playlists)} playlists in your library.")



import os
import requests
from bs4 import BeautifulSoup
from ytmusicapi import YTMusic

# Optional Troubleshooting Step - Check for browser.json before doing anything else
if not os.path.exists("browser.json"):
    print("browser.json not found.")
    print("You need to authenticate with YouTube Music first.")
    print("Run one of these commands in your terminal from this project folder:\n")
    print("  Mac:     pbpaste | ytmusicapi browser")
    print("  Windows: ytmusicapi browser\n")
    print("Copy the request headers from Firefox first.")
    print("This will create browser.json.")
    exit()

# Scraping Bakeboard Hot 100
# date = input("Which year do you want to travel to? Type the date in this format YYYY-MM-DD: ")
date="2026-02-14"
url = f"https://appbrewery.github.io/bakeboard-hot-100/{date}"
response = requests.get(url)

soup = BeautifulSoup(response.text, "html.parser")
song_names = [tag.getText().strip() for tag in soup.select("h3.chart-entry__title")]
# print(song_names)

yt = YTMusic("browser.json")

# print(f"Found {len(playlists)} playlists in your library.")

PLAYLIST_NAME = f"{date} Billboard 100"

# Check if playlist already exists
playlist_id = None
playlists = yt.get_library_playlists(limit=100)

for p in playlists:
    if p["title"] == PLAYLIST_NAME:
        playlist_id = p["playlistId"]
        break

if playlist_id:
    print("This playlist already exists.")
else:
    playlist_id = yt.create_playlist(
        PLAYLIST_NAME,
        f"Playlist with the hottest songs from {date}",
        privacy_status="PRIVATE",
    )
    print("Playlist created.")


for song in song_names:
    try:
        search_results = yt.search(song, filter="songs", limit=1)
        yt.add_playlist_items(playlist_id, [search_results[0]["videoId"]])
        print(f"Added: {song}")
    except Exception as e:
        print(f"Skipped: {song} | Reason: {e}")

