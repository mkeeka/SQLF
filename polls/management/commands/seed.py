from django.core.management.base import BaseCommand
from polls.models import User, Quiz, Question
from faker import Faker
from random import randint, choice

user_fixtures = [
    {'username': 'johndoe', 'email': 'john.doe@example.org', 'first_name': 'John', 'last_name': 'Doe', 'role': User.Role.STUDENT},
    {'username': 'janedoe', 'email': 'jane.doe@example.org', 'first_name': 'Jane', 'last_name': 'Doe', 'role': User.Role.TEACHER},
]

class Command(BaseCommand):
    """Build automation command to seed the database."""

    USER_COUNT = 500
    QUIZ_COUNT = 100
    DEFAULT_PASSWORD = 'Password123@'
    help = 'Seeds the database with sample data'

    def __init__(self):
        self.faker = Faker('en_GB')

    def handle(self, *args, **options):
        self.create_users()
        self.users = User.objects.all()
        self.generate_quizzes()
        self.quizzes = Quiz.objects.all()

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
        email = create_email(first_name, last_name)
        username = create_username(first_name, last_name)
        role = User.Role.STUDENT
        if randint(0,29) == 0:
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

    def generate_quizzes(self):
        quiz_count = Quiz.objects.count()
        while quiz_count < self.QUIZ_COUNT:
            print(f"Seeding quiz {quiz_count}/{self.QUIZ_COUNT}", end='\r')
            self.generate_quiz()
            quiz_count = Quiz.objects.count()
        print("Quiz seeding complete.      ")

    def generate_quiz(self):
        Quiz.objects.create(
            title=self.faker.sentence(),
            description=self.faker.text(),
            created_by=choice(self.users.filter(role=User.Role.TEACHER)),
            created_at=self.faker.date_time_this_year(),
        )
        self.generate_questions()

    def generate_questions(self):
        quiz = Quiz.objects.last()
        for _ in range(5):
            Question.objects.create(
                quiz=quiz,
                text=self.faker.text(),
                option_1=self.faker.word(),
                option_2=self.faker.word(),
                option_3=self.faker.word(),
                option_4=self.faker.word(),
                correct_option=randint(1, 4),
            )

def create_username(first_name, last_name):
    return first_name.lower() + last_name.lower()

def create_email(first_name, last_name):
    return first_name + '.' + last_name + '@example.org'
