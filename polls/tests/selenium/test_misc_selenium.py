from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from selenium import webdriver
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.firefox import GeckoDriverManager
from selenium.webdriver.common.by import By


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

    def test_page_title(self):
        self.selenium.get(f'{self.live_server_url}')
        self.assertEqual(self.selenium.title, 'Poll Monkey')
    
    def test_home_nav_link(self):
        self.selenium.get(f'{self.live_server_url}')
        home_link = self.selenium.find_element(By.ID, 'home')
        home_link.click()
        self.assertEqual(self.selenium.current_url, f'{self.live_server_url}/home/')
    
    

    
