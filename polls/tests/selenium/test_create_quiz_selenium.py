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

    def test_create_quiz_MCQ(self):
        test_username = 'testuser'
        test_password = 'secretpassword'
        User.objects.create_user(
            username=test_username, 
            first_name='test', 
            last_name='user', 
            password=test_password, 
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

        self.selenium.get(f'{self.live_server_url}/create-quiz/')

        WebDriverWait(self.selenium, 5)

        WebDriverWait(self.selenium, 10).until(EC.presence_of_element_located((By.NAME, 'title')))

        title = self.selenium.find_element(By.CLASS_NAME, 'textinput')
        title.send_keys('Test Quiz')
        WebDriverWait(self.selenium, 5)

        create_quiz = WebDriverWait(self.selenium, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[type="submit"]'))
        )
        self.selenium.execute_script("arguments[0].click();", create_quiz)

        WebDriverWait(self.selenium, 10).until(
            lambda driver: driver.current_url != f"{self.live_server_url}/create-quiz/"
        )

        print("Updated URL:", self.selenium.current_url) 

        WebDriverWait(self.selenium, 10).until(
            lambda driver: driver.execute_script("return document.readyState") == "complete"
        )

        MCQ_question = WebDriverWait(self.selenium, 10).until(
            EC.element_to_be_clickable((By.ID, "id_question_type_0"))
        )
        MCQ_question.click()

        continue_button = self.selenium.find_element(By.CLASS_NAME, 'form-button')
        self.selenium.execute_script("arguments[0].scrollIntoView();", continue_button)
        continue_button.click()

        question_text = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.NAME, 'text'))
        )
        question_text.send_keys('What is the capital of France?')

        option_1 = self.selenium.find_element(By.NAME, 'option_1')
        option_1.send_keys('Paris')

        option_2 = self.selenium.find_element(By.NAME, 'option_2')
        option_2.send_keys('London')

        option_3 = self.selenium.find_element(By.NAME, 'option_3')
        option_3.send_keys('Berlin')

        option_4 = self.selenium.find_element(By.NAME, 'option_4')
        option_4.send_keys('Madrid')

        correct_option_1 = self.selenium.find_element(By.NAME, 'is_correct_option_1')
        self.selenium.execute_script("arguments[0].scrollIntoView();", correct_option_1)
        correct_option_1.click()

        save_quiz_button = self.selenium.find_element(By.CLASS_NAME, 'form-button')
        self.selenium.execute_script("arguments[0].scrollIntoView();", save_quiz_button)
        save_quiz_button.click()

        success_message = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'alert-success'))
        ).text

        quiz_title = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'quiz-view-title'))
        ).text

        self.assertEqual(success_message, 'Quiz saved successfully!')
        self.assertEqual(quiz_title, 'Test Quiz')

    def test_create_quiz_WRITTEN(self):
        test_username = 'testuser'
        test_password = 'secretpassword'
        User.objects.create_user(
            username=test_username, 
            first_name='test', 
            last_name='user', 
            password=test_password, 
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

        self.selenium.get(f'{self.live_server_url}/create-quiz/')

        WebDriverWait(self.selenium, 5)

        WebDriverWait(self.selenium, 10).until(EC.presence_of_element_located((By.NAME, 'title')))

        title = self.selenium.find_element(By.CLASS_NAME, 'textinput')
        title.send_keys('Test Quiz')
        WebDriverWait(self.selenium, 5)

        create_quiz = WebDriverWait(self.selenium, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[type="submit"]'))
        )
        self.selenium.execute_script("arguments[0].click();", create_quiz)

        WebDriverWait(self.selenium, 10).until(
            lambda driver: driver.current_url != f"{self.live_server_url}/create-quiz/"
        )

        print("Updated URL:", self.selenium.current_url) 

        WebDriverWait(self.selenium, 10).until(
            lambda driver: driver.execute_script("return document.readyState") == "complete"
        )

        written_question = WebDriverWait(self.selenium, 10).until(
            EC.element_to_be_clickable((By.ID, "id_question_type_1"))
        )
        written_question.click()

        continue_button = self.selenium.find_element(By.CLASS_NAME, 'form-button')
        self.selenium.execute_script("arguments[0].scrollIntoView();", continue_button)
        continue_button.click()

        question_text = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.NAME, 'text'))
        )
        question_text.send_keys('What is the capital of France?')

        answer_text = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.NAME, 'answer'))
        )

        answer_text.send_keys('Paris')

        save_quiz_button = WebDriverWait(self.selenium, 15).until(
            EC.visibility_of_element_located((By.ID, 'save-quiz'))
        )

        self.selenium.execute_script("arguments[0].scrollIntoView({block: 'center'});", save_quiz_button)

        self.selenium.execute_script("arguments[0].click();", save_quiz_button)

        WebDriverWait(self.selenium, 15).until(
            lambda driver: driver.execute_script("return document.readyState") == "complete" 
            and "/search/" in driver.current_url
        )


        success_message = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'alert-success'))
        ).text

        quiz_title = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'quiz-view-title'))
        ).text

        self.assertEqual(success_message, 'Quiz saved successfully!')
        self.assertEqual(quiz_title, 'Test Quiz')

    def test_create_quiz_dragNdrop(self):
        test_username = 'testuser'
        test_password = 'secretpassword'
        User.objects.create_user(
            username=test_username, 
            first_name='test', 
            last_name='user', 
            password=test_password, 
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

        self.selenium.get(f'{self.live_server_url}/create-quiz/')

        WebDriverWait(self.selenium, 5)

        WebDriverWait(self.selenium, 10).until(EC.presence_of_element_located((By.NAME, 'title')))

        title = self.selenium.find_element(By.CLASS_NAME, 'textinput')
        title.send_keys('Test Quiz')
        WebDriverWait(self.selenium, 5)

        create_quiz = WebDriverWait(self.selenium, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[type="submit"]'))
        )
        self.selenium.execute_script("arguments[0].click();", create_quiz)

        WebDriverWait(self.selenium, 10).until(
            lambda driver: driver.current_url != f"{self.live_server_url}/create-quiz/"
        )

        print("Updated URL:", self.selenium.current_url) 

        WebDriverWait(self.selenium, 10).until(
            lambda driver: driver.execute_script("return document.readyState") == "complete"
        )

        dnd_button = WebDriverWait(self.selenium, 10).until(
            EC.element_to_be_clickable((By.ID, "id_question_type_2"))
        )
        dnd_button.click()

        continue_button = self.selenium.find_element(By.CLASS_NAME, 'form-button')
        self.selenium.execute_script("arguments[0].scrollIntoView();", continue_button)
        continue_button.click()

        question_text = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.NAME, 'question_text_field'))
        )
        question_text.send_keys('The Capital of France is ___')

        draggable_text = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.NAME, 'draggable_words_field'))
        )

        draggable_text.send_keys('Paris\nLondon\nBerlin\nMadrid')

        correct_text = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.NAME, 'correct_answer_field'))
        )

        correct_text.send_keys('Paris')

        save_quiz_button = WebDriverWait(self.selenium, 15).until(
            EC.visibility_of_element_located((By.ID, 'save-quiz'))
        )

        self.selenium.execute_script("arguments[0].scrollIntoView({block: 'center'});", save_quiz_button)

        self.selenium.execute_script("arguments[0].click();", save_quiz_button)

        WebDriverWait(self.selenium, 15).until(
            lambda driver: driver.execute_script("return document.readyState") == "complete" 
            and "/search/" in driver.current_url
        )


        success_message = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'alert-success'))
        ).text

        quiz_title = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, 'quiz-view-title'))
        ).text

        self.assertEqual(success_message, 'Quiz saved successfully!')
        self.assertEqual(quiz_title, 'Test Quiz')

