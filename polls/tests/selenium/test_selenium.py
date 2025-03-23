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
        options.add_argument("--headless")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920x1080")
        cls.selenium = webdriver.Firefox(
            service=Service(GeckoDriverManager().install()), options=options
        )
        cls.selenium.implicitly_wait(10)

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


    def test_page_title(self):
        self.selenium.get(f'{self.live_server_url}')
        self.assertEqual(self.selenium.title, 'Poll Monkey')

    def test_login(self):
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
        teacher_title = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.ID, 'teacher-home'))
        ).text

        create_quiz_button = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.ID, 'create-quiz-button'))
        ).text

        self.assertEqual(teacher_title, 'Teacher Home')
        self.assertEqual(create_quiz_button, 'Create Quiz')
        self.assertEqual(self.selenium.current_url, f'{self.live_server_url}/home/')
    
    def test_logout(self):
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

        user_logo = WebDriverWait(self.selenium, 10).until(
            EC.presence_of_element_located((By.ID, 'user-account-dropdown'))
        )
        user_logo.click()


        logout_button = self.selenium.find_element(By.ID, 'user-logout')
        logout_button.click()

        self.assertEqual(self.selenium.title, 'Poll Monkey')
        self.assertEqual(self.selenium.current_url, f'{self.live_server_url}/home/')
    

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

