from django.core.management.base import BaseCommand
from polls.models import User, Quiz, MultipleChoiceQuestion, WrittenQuestion, DragDropQuestion
from faker import Faker
from random import randint, choice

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
    """Build automation command to seed the database."""
    USER_COUNT = 100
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

    def generate_quizzes(self):
        self.generate_quiz_fixtures()
        quiz_count = Quiz.objects.count()
        while quiz_count < self.QUIZ_COUNT:
            print(f"Seeding quiz {quiz_count}/{self.QUIZ_COUNT}", end='\r')
            self.generate_quiz()
            quiz_count = Quiz.objects.count()
        print("Quiz seeding complete.      ")

    def generate_quiz_fixtures(self):
        teacher = self.users.filter(role=User.Role.TEACHER).first()
        if teacher:
            for data in quiz_fixtures:
                quiz = Quiz.objects.create(
                    title=data['title'],
                    description=data['description'],
                    created_by=teacher,
                    created_at=self.faker.date_time_this_year(),
                )
                # Generate questions for the quiz
                self.generate_questions(quiz)


    def generate_quiz(self):
        quiz = Quiz.objects.create(
            title=self.faker.sentence(),
            description=self.faker.text(),
            created_by=choice(self.users.filter(role=User.Role.TEACHER)),
            created_at=self.faker.date_time_this_year(),
            hits=randint(0, 1000),
        )
        self.generate_questions(quiz)


    def create_questions(self, quiz, questions):
        for q in questions:
            if q.get("question_type") == "DRAG_DROP":
                DragDropQuestion.objects.create(
                    quiz=quiz,
                    text=q["text"],
                    question_type="DRAG_DROP",
                    correct_answer=q["correct_answer"],
                    draggable_words=q["draggable_words"],
                )
            elif q.get("question_type") == "MCQ":
                MultipleChoiceQuestion.objects.create(
                    quiz=quiz,
                    text=q["text"],
                    question_type="MCQ",
                    option_1=q["options"][0],
                    option_2=q["options"][1],
                    option_3=q["options"][2],
                    option_4=q["options"][3],
                    is_correct_option_1=q.get("is_correct_option_1", False),
                    is_correct_option_2=q.get("is_correct_option_2", False),
                    is_correct_option_3=q.get("is_correct_option_3", False),
                    is_correct_option_4=q.get("is_correct_option_4", False),
                )
            else:
                WrittenQuestion.objects.create(
                    quiz=quiz,
                    text=q["text"],
                    question_type="WRITTEN",
                )

    def generate_questions(self, quiz):
        self.generate_mcq_questions(quiz)
        self.generate_written_questions(quiz)
        self.generate_drag_drop_questions(quiz)
    
    def generate_mcq_questions(self, quiz):
        for _ in range(5):
            correct_option = randint(0, 3)
            is_correct_option = [False, False, False, False]
            is_correct_option[correct_option] = True
            if randint(1, 3) == 1:
                is_correct_option[randint(0, 3)] = True

            MultipleChoiceQuestion.objects.create(
                quiz=quiz,
                text=self.faker.text(),
                question_type="MCQ",
                option_1=self.faker.word(),
                option_2=self.faker.word(),
                option_3=self.faker.word(),
                option_4=self.faker.word(),
                is_correct_option_1=is_correct_option[0],
                is_correct_option_2=is_correct_option[1],
                is_correct_option_3=is_correct_option[2],
                is_correct_option_4=is_correct_option[3],
            )
    
    def generate_written_questions(self, quiz):
        for _ in range(5):
            WrittenQuestion.objects.create(
                quiz=quiz,
                text=self.faker.text(),
                question_type="WRITTEN",
            )
    
    def generate_drag_drop_questions(self, quiz):
        for _ in range(5):
            random_words = [self.faker.word() for _ in range(10)]

            DragDropQuestion.objects.create(
                quiz=quiz,
                text=self.faker.text(),
                draggable_words=random_words,
                correct_answer=self.faker.text(),
                question_type="DRAG_DROP",
            )

def create_username(first_name, last_name):
    return first_name.lower() + last_name.lower()

def create_email(first_name, last_name):
    return first_name + '.' + last_name + '@example.org'
