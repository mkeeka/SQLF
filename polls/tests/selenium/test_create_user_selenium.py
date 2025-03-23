from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from selenium import webdriver
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.firefox import GeckoDriverManager
from django.contrib.auth.models import User
from polls.models import User

class MySeleniumTests(StaticLiveServerTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        options = webdriver.FirefoxOptions()

        options.add_argument("--window-size=2000x2000")
        cls.selenium = webdriver.Firefox(
            service=Service(GeckoDriverManager().install()), options=options
        )
        cls.selenium.implicitly_wait(10)
        cls.selenium.maximize_window()
        

    @classmethod
    def tearDownClass(cls):
        cls.selenium.quit() 
    def test_signup_student(self):
            self.selenium.get(f'{self.live_server_url}/signup/')

            WebDriverWait(self.selenium, 10).until(
                EC.presence_of_element_located((By.NAME, 'first_name'))
            )

            first_name_input = self.selenium.find_element(By.NAME, 'first_name')
            last_name_input = self.selenium.find_element(By.NAME, 'last_name')
            email_input = self.selenium.find_element(By.NAME, 'email')
            username_input = self.selenium.find_element(By.NAME, 'username')
            password1_input = self.selenium.find_element(By.NAME, 'password1')
            password2_input = self.selenium.find_element(By.NAME, 'password2')

            first_name_input.send_keys('test')
            last_name_input.send_keys('user')
            email_input.send_keys('testuser@gmail.com')
            username_input.send_keys('testuser')
            password1_input.send_keys('Password123@')
            password2_input.send_keys('Password123@')

            signup_button = self.selenium.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
            signup_button.click()

            success_message = success_message = WebDriverWait(self.selenium, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, 'alert-success'))
            ).text

            self.assertEqual(success_message, 'Account created for testuser')
            self.assertEqual(self.selenium.current_url, f'{self.live_server_url}/home/')

    def test_signup_teacher(self):
        self.selenium.get(f'{self.live_server_url}/signup/')

        WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.NAME, 'first_name'))
        )

        first_name_input = self.selenium.find_element(By.NAME, 'first_name')
        last_name_input = self.selenium.find_element(By.NAME, 'last_name')
        email_input = self.selenium.find_element(By.NAME, 'email')
        username_input = self.selenium.find_element(By.NAME, 'username')
        password1_input = self.selenium.find_element(By.NAME, 'password1')
        password2_input = self.selenium.find_element(By.NAME, 'password2')
        role = self.selenium.find_element(By.ID, 'id_is_teacher')

        first_name_input.send_keys('test')
        last_name_input.send_keys('user')
        email_input.send_keys('testuser@gmail.com')
        username_input.send_keys('testuserteacher')
        password1_input.send_keys('Password123@')
        password2_input.send_keys('Password123@')
        role.click()

        signup_button = self.selenium.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        signup_button.click()

        success_message = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'alert-success'))
        ).text

        teach_home = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'title'))
        ).text

        self.assertEqual(success_message, 'Account created for testuserteacher')
        self.assertEqual(teach_home, 'Teacher Home')
        self.assertEqual(self.selenium.current_url, f'{self.live_server_url}/home/')