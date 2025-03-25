from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from selenium import webdriver
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait 
from webdriver_manager.firefox import GeckoDriverManager
from selenium.webdriver.common.by import By
from polls.models import Quiz, User
from polls.models import MultipleChoiceQuestion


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


    def test_run_quiz_selenium(self):
        test_username = 'testuser'
        test_password = 'secretpassword'
        User.objects.create_user(username=test_username, first_name='test', last_name='user', password=test_password, role=User.Role.TEACHER)

        self.selenium.get(f'{self.live_server_url}/accounts/login/')

        username_input = self.selenium.find_element(By.NAME, 'username')
        password_input = self.selenium.find_element(By.NAME, 'password')

        username_input.send_keys(test_username)
        password_input.send_keys(test_password)

        login_button = self.selenium.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        login_button.click()

        self.assertEqual(self.selenium.current_url, f'{self.live_server_url}/home/')
        print("1." + self.selenium.current_url)
        Quiz.objects.create(
            title='Test Quiz',
            description='This is a test quiz',
            created_by=User.objects.get(username='testuser')
        )
        MultipleChoiceQuestion.objects.create(
            quiz=Quiz.objects.get(title='Test Quiz'),
            text='What is 1 + 1?',
            question_type='MCQ',
            option_1='1',
            option_2='2',
            option_3='3',
            option_4='4',
            is_correct_option_2=True
        )
        
        quiz_id = Quiz.objects.get(title='Test Quiz').id
        print(f"Quiz ID: {quiz_id}")
        self.selenium.get(f"{self.live_server_url}/search/{quiz_id}/")
        print("2." + self.selenium.current_url)

        run_quiz_button = self.selenium.find_element(By.ID, 'run-quiz')
        run_quiz_button.click()
        WebDriverWait(self.selenium, 10).until(
            EC.url_to_be(f'{self.live_server_url}/polls/quizController/testuser/')
        )

        self.assertEqual(self.selenium.current_url, f'{self.live_server_url}/polls/quizController/testuser/')