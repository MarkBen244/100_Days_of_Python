from bs4 import BeautifulSoup
import requests

response=requests.get(url="https://appbrewery.github.io/news.ycombinator.com/")

yc_web_page=response.text

soup=BeautifulSoup(yc_web_page,"html.parser")
articles=soup.find_all(name="a",class_="storylink")
article_texts=[]
article_links=[]

for article_tag in articles:
    text=article_tag.getText()
    article_texts.append(text)
    article_link=article_tag.get("href")
    article_links.append(article_link)


article_upvotes = [
    score.getText()
    for score in soup.find_all(name="span", class_="score")
]

# print (article_text)
# print(article_links)
# print(int(article_upvotes[0].split()[0]))

# -----------FINDING THE MOST POLULAR POSTS---------------#
largest_number=max(article_upvotes)
largest_index=article_upvotes.index(largest_number)
print (article_texts[largest_index])
print(article_links[largest_index])