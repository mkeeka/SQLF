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
        super().tearDownClass()
    

    def test_change_password(self):
        test_username = 'testuser'
        test_password = 'secretpassword'
        test_email = 'test@gmail.com'
        User.objects.create_user(
            username=test_username, 
            first_name='test', 
            last_name='user', 
            password=test_password, 
            email=test_email,
            role=User.Role.TEACHER
        )

        self.selenium.get(f'{self.live_server_url}/accounts/login/')

        username_input = self.selenium.find_element(By.NAME, 'username')
        password_input = self.selenium.find_element(By.NAME, 'password')
        submit_button = self.selenium.find_element(By.CSS_SELECTOR, 'button[type="submit"]')

        username_input.send_keys(test_username)
        password_input.send_keys(test_password)
        
        self.selenium.execute_script("arguments[0].scrollIntoView();", submit_button)

        submit_button.click()

        self.selenium.get(f'{self.live_server_url}/password/')

        old_password_text = self.selenium.find_element(By.NAME, 'old_password')
        old_password_text.clear()
        old_password_text.send_keys("secretpassword")
        new_password_text1 = self.selenium.find_element(By.NAME, 'new_password1')
        new_password_text1.clear()
        new_password_text1.send_keys('NewPassword123@')

        new_password_text2 = self.selenium.find_element(By.NAME, 'new_password2')
        new_password_text2.clear()
        new_password_text2.send_keys('NewPassword123@')

        submit_button = self.selenium.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        submit_button.click()

        WebDriverWait(self.selenium, 5).until(
            EC.url_matches(f'{self.live_server_url}/accounts/login/')
        )

        self.assertEqual(self.selenium.current_url, f'{self.live_server_url}/accounts/login/')
        username_input = self.selenium.find_element(By.NAME, 'username')
        username_input.send_keys(test_username)
        password_input = self.selenium.find_element(By.NAME, 'password')
        password_input.send_keys('NewPassword123@')

        submit_button = self.selenium.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        submit_button.click()
        self.assertEqual(self.selenium.current_url, f'{self.live_server_url}/home/')


