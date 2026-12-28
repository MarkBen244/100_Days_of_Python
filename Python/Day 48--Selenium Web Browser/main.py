from selenium import webdriver
from selenium.webdriver.common.by import By


# Keep Chrome Open
chrome_options=webdriver.ChromeOptions()
chrome_options.add_experimental_option("detach",True)

URL="https://python.org/"

driver=webdriver.Chrome(options=chrome_options)
driver.get(URL)

# price_dollar=driver.find_element(By.CLASS_NAME,value="a-price-whole")
# price_cents=driver.find_element(By.CLASS_NAME,value="a-price-fraction")

# print(f"The price is {price_dollar.text}.{price_cents.text}")

# search_bar=driver.find_element(By.NAME,value="q")
# print(search_bar.get_attribute("placeholder"))



# bug_link=driver.find_element(By.XPATH,value="//*[@id='site-map']/div[2]/div/ul/li[3]/a")

# print(bug_link.text)

events=driver.find_element(By.CLASS_NAME, value="menu")
print(events.text)
driver.quit()



