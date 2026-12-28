from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

chrome_options=webdriver.EdgeOptions()
chrome_options.add_experimental_option("detach",True)

URL="https://en.wikipedia.org/wiki/Main_Page"

driver=webdriver.Edge(options=chrome_options)
driver.get(URL)

# article=driver.find_element(By.XPATH, value="//*[@id='mwDw']")
# articles=driver.find_element(By.LINK_TEXT,value="Content portals")


# search_button = driver.find_element(By.CLASS_NAME, value="search-toggle")
# search_button.click()

search_input = driver.find_element(By.ID, value="searchInput")
search_input.send_keys("python", Keys.ENTER)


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
