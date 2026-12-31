from bs4 import BeautifulSoup
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import time

# -------------------------BEAUTIFUL SOUP-------------------------------------#
google_form_link="https://forms.gle/157x2C2ZbcmRMMpq9"
URL = "https://appbrewery.github.io/Zillow-Clone/"

# Write your code below this line 👇
response=requests.get(URL)
website_html=response.text
soup=BeautifulSoup(website_html,"html.parser")
prices = [
    int(price.get_text().replace("$", "").replace(",", "").split("+")[0].split("/")[0].split(" ")[0])
    for price in soup.find_all(name="span", class_="PropertyCardWrapper__StyledPriceLine")
]
links = [tag.get("href") for tag in soup.find_all(name="a", class_="property-card-link")]
address = [tag.getText().strip().replace("|","") for tag in soup.find_all(name="address")]



chrome_options = webdriver.EdgeOptions()
chrome_options.add_experimental_option("detach", True)
driver = webdriver.Edge(options=chrome_options)
driver.get(google_form_link)
time.sleep(2)



for e in range(len(address)):
    input_address=driver.find_element(By.XPATH,value="//*[@id='mG61Hd']/div[2]/div/div[2]/div[1]/div/div/div[2]/div/div[1]/div/div[1]/input")
    input_address.send_keys(f"{address[e]}")


    input_price=driver.find_element(By.XPATH,value="//*[@id='mG61Hd']/div[2]/div/div[2]/div[2]/div/div/div[2]/div/div[1]/div/div[1]/input")
    input_price.send_keys(f"{prices[e]}")

    input_link=driver.find_element(By.XPATH,value="//*[@id='mG61Hd']/div[2]/div/div[2]/div[3]/div/div/div[2]/div/div[1]/div/div[1]/input")
    input_link.send_keys(f"{links[e]}")

    submit_button=driver.find_element(By.XPATH,value="//*[@id='mG61Hd']/div[2]/div/div[3]/div[1]/div[1]/div/span/span")
    submit_button.click()
    time.sleep(2)

    re_submit_forms=driver.find_element(By.XPATH,value="/html/body/div[1]/div[2]/div[1]/div/div[4]/a")
    re_submit_forms.click()
    time.sleep(2)

driver.quit()

