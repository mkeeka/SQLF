from django.core.management.base import BaseCommand
from polls.models import User, Quiz, MultipleChoiceQuestion, WrittenQuestion, DragDropQuestion
from random import randint
from faker import Faker

user_fixtures = [
    {'username': 'johndoe', 'email': 'john.doe@example.org', 'first_name': 'John', 'last_name': 'Doe', 'role': User.Role.STUDENT},
    {'username': 'janedoe', 'email': 'jane.doe@example.org', 'first_name': 'Jane', 'last_name': 'Doe', 'role': User.Role.TEACHER},
]

quiz_fixtures = [
    {'title': 'Science Quiz', 'description': 'A quiz on basic science', 'created_by': 'janedoe'},
    {'title': 'Math Quiz', 'description': 'A quiz on basic mathematics', 'created_by': 'janedoe'},
    {'title': 'History Quiz', 'description': 'A quiz on world history', 'created_by': 'janedoe'},
]

question_fixtures = [
    {'type': 'MCQ', 'text': 'What is the capital of France?', 'options': ['Paris', 'London', 'Berlin', 'Rome'], 'correct_option': 0},
    {'type': 'MCQ', 'text': 'Which element is known as the "king of metals"?', 'options': ['Gold', 'Silver', 'Iron', 'Copper'], 'correct_option': 0},
    {'type': 'WRITTEN', 'text': 'Describe the process of photosynthesis.', 'answer': "The process is that plants take in sunlight to make energy"},
    {'type': 'WRITTEN', 'text': 'What are the main causes of climate change?', 'answer': "Fossil fuels burn which warms up the planet"},
    {'type': 'DRAG_DROP', 'text': 'The country France has the capital city ___ ', 'draggable_words': ['Paris', 'London', 'Tokyo', 'Berlin'], 'correct_answer': 'Paris'}
]

class Command(BaseCommand):
    USER_COUNT = 100
    QUIZ_COUNT = 100
    DEFAULT_PASSWORD = 'Password123@'
    help = 'Seeds the database with sample data'

    def __init__(self):
        self.faker = Faker('en_GB')

    def handle(self, *args, **options):
        self.create_users()
        self.users = User.objects.all()
        self.create_quizzes()

    def create_users(self):
        self.generate_user_fixtures()
        self.generate_random_users()

    def generate_user_fixtures(self):
        for data in user_fixtures:
            self.create_user(data)

    def generate_random_users(self):
        user_count = User.objects.count()
        while user_count < self.USER_COUNT:
            print(f"Seeding user {user_count}/{self.USER_COUNT}", end='\r')
            self.generate_user()
            user_count = User.objects.count()
        print("User seeding complete.      ")

    def generate_user(self):
        first_name = self.faker.first_name()
        last_name = self.faker.last_name()
        email = self.create_email(first_name, last_name)
        username = self.create_username(first_name, last_name)
        role = User.Role.STUDENT
        if randint(0, 29) == 0:
            role = User.Role.TEACHER
        self.try_create_user({'username': username, 'email': email, 'first_name': first_name, 'last_name': last_name, 'role': role})

    def try_create_user(self, data):
        try:
            self.create_user(data)
        except:
            pass

    def create_user(self, data):
        User.objects.create_user(
            username=data['username'],
            email=data['email'],
            password=Command.DEFAULT_PASSWORD,
            first_name=data['first_name'],
            last_name=data['last_name'],
            role=data['role'],
        )

    def create_quizzes(self):
        teacher_jane = User.objects.get(username='janedoe')
        quiz_count = Quiz.objects.count()

        while quiz_count < self.QUIZ_COUNT - len(quiz_fixtures):
            title = self.faker.bs().title()
            description = self.faker.text(max_nb_chars=200)
            teacher_user = self.get_random_teacher()

            print(f"Seeding quiz {quiz_count}/{self.QUIZ_COUNT}", end='\r')

            quiz = Quiz.objects.create(
                title=title,
                description=description,
                created_by=teacher_user,
                created_at=self.faker.date_this_year(),
            )
            self.create_questions_for_quiz(quiz)
            quiz_count += 1

        for quiz_data in quiz_fixtures:
            print(f"Seeding quiz {quiz_count}/{self.QUIZ_COUNT}", end='\r')
            quiz = Quiz.objects.create(
                title=quiz_data['title'],
                description=quiz_data['description'],
                created_by=teacher_jane,
                created_at=self.faker.date_this_year(),
            )
            self.create_questions_for_quiz(quiz)
            quiz_count += 1

        print("Quiz seeding complete.      ")



    def create_questions_for_quiz(self, quiz):
        question_count = randint(1, 5)

        for _ in range(question_count):
            question_data = self.faker.random_element(question_fixtures)

            if question_data['type'] == 'MCQ':
                self.create_mcq_question(quiz, question_data)
            elif question_data['type'] == 'WRITTEN':
                self.create_written_question(quiz, question_data)
            elif question_data['type'] == 'DRAG_DROP':
                self.create_dragdrop_question(quiz, question_data)

    def create_mcq_question(self, quiz, data):
        MultipleChoiceQuestion.objects.create(
            quiz=quiz,
            text=data['text'],
            question_type='MCQ',
            option_1=data['options'][0],
            option_2=data['options'][1],
            option_3=data['options'][2],
            option_4=data['options'][3],
            is_correct_option_1=data['correct_option'] == 0,
            is_correct_option_2=data['correct_option'] == 1,
            is_correct_option_3=data['correct_option'] == 2,
            is_correct_option_4=data['correct_option'] == 3
        )

    def create_written_question(self, quiz, data):
        WrittenQuestion.objects.create(
            quiz=quiz,
            text=data['text'],
            question_type='WRITTEN',
            answer=data['answer']  
        )


    def create_dragdrop_question(self, quiz, data):
        DragDropQuestion.objects.create(
            quiz=quiz,
            text=data['text'],
            question_type='DRAG_DROP',
            correct_answer=data['correct_answer'],
            draggable_words=data['draggable_words']
        )

    def get_random_teacher(self):
        return User.objects.filter(role=User.Role.TEACHER).order_by('?').first()

    def create_email(self, first_name, last_name):
        return f"{first_name.lower()}.{last_name.lower()}@example.com"

    def create_username(self, first_name, last_name):
        return f"{first_name.lower()}{last_name.lower()}{randint(1, 100)}"
