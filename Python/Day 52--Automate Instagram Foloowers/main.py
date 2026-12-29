import os
from pathlib import Path

from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import time
from selenium.common.exceptions import ElementClickInterceptedException

# Read the login details from the .env file next to this script
load_dotenv(Path(__file__).with_name(".env"))

ACCOUNT_EMAIL = os.environ["ACCOUNT_EMAIL"]
ACCOUNT_PASSWORD = os.environ["ACCOUNT_PASSWORD"]

URL="https://app.100daysofpython.dev/services/share-a-naan"

SIMILAR_ACCOUNT="chefsteps"


class InstaFollower():

    def __init__(self):
        chrome_options = webdriver.EdgeOptions()
        chrome_options.add_experimental_option("detach", True)  # keep the browser open
        self.driver = webdriver.Edge(options=chrome_options)
        self.driver.get(URL)

    def login(self):
        self.email_input = self.driver.find_element(By.XPATH,value="/html/body/div/aside/div/form/input[1]")
        self.email_input.clear()
        self.email_input.send_keys(ACCOUNT_EMAIL)

        self.password_input = self.driver.find_element(By.XPATH, "/html/body/div/aside/div/form/input[2]")
        self.password_input.clear()
        self.password_input.send_keys(ACCOUNT_PASSWORD)

        self.submit_btn = self.driver.find_element(By.XPATH, "/html/body/div/aside/div/form/button")
        self.submit_btn.click()
        time.sleep(2)

        self.pop_up_botton=self.driver.find_element(By.XPATH, "//*[@id='popup-save-login']/div/div[2]")
        self.pop_up_botton.click()
        time.sleep(2)

        pop_up_botton2=self.driver.find_element(By.XPATH, "//*[@id='popup-notifications']/div/button[2]")
        pop_up_botton2.click()


    def find_followers(self):
        self.driver.get(f"{URL}/u/{SIMILAR_ACCOUNT}/followers")
        time.sleep(2)

        # The scrollable element inside the followers dialog. Inspect to confirm the class.
        modal = self.driver.find_element(By.CSS_SELECTOR, ".followers-scroll")
        for _ in range(10):
            # "scroll this element to the bottom" → loads the next batch of followers
            self.driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", modal)
            time.sleep(1)

    def follow(self):
        all_buttons = self.driver.find_elements(By.CSS_SELECTOR, ".followers-scroll button")
        for button in all_buttons:
            try:
                button.click()
                time.sleep(1)
            except ElementClickInterceptedException:
                # An "Unfollow?" dialog opened (you already follow this account).
                cancel = self.driver.find_element(By.XPATH, "//button[contains(text(), 'Cancel')]")
                cancel.click()


bot = InstaFollower()
bot.login()
bot.find_followers()
bot.follow()