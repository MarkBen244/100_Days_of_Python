from bs4 import BeautifulSoup
import requests


URL="https://appbrewery.github.io/instant_pot/"
response=requests.get(URL)

soup = BeautifulSoup(response.text, "html.parser")
# price_whole_number = [tag.getText().strip() for tag in soup.select("span.a-price-whole")]
# price_fraction = [tag.getText().strip() for tag in soup.select("span.a-price-fraction")]
# price=f"{price_whole_number[0]}{price_fraction[0]}"
# print(price)

price = soup.find(class_="a-offscreen").get_text()

price_without_currency = price.split("$")[1]

price_as_float = float(price_without_currency)
print(price_as_float)