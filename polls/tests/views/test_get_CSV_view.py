from django.test import TestCase
from django.urls import reverse
from polls.models import User, Quiz, QuestionResponse
from polls.models.QuestionResponse import QuestionResponse
from polls.models.Quiz import MultipleChoiceQuestion, WrittenQuestion
from polls.models.QuestionResponse import QuestionWrittenResponse, QuestionMCQResponse, QuestionDragDropResponse

class GetCSVViewTestCase(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
        "polls/tests/fixtures/default_quizzes.json",
        "polls/tests/fixtures/default_questionResponse.json",
    ]
    def setUp(self):
        self.teacher = User.objects.get(pk=2)
        self.student = User.objects.get(pk=1)
        self.quiz = Quiz.objects.get(pk=3)
        self.client.force_login(self.teacher)
        self.export_url = reverse("export_quiz_csv", kwargs={"quiz_id": self.quiz.pk})
    
    def test_export_csv_includes_question_responses(self):
        response = self.client.get(self.export_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")

        csv_content = response.content.decode("utf-8")

        self.assertIn("What is 1 + 1?", csv_content)
        self.assertIn("2", csv_content)
        self.assertIn("Yes", csv_content) 

        self.assertIn("What is the sun?", csv_content)
        self.assertIn("Moon", csv_content)
        self.assertIn("No", csv_content)

        self.assertIn("johndoe", csv_content) 

        print("CSV export includes QuestionResponse data as expected!")
        
    def test_empty_csv(self):
        QuestionMCQResponse.objects.filter(host=2).delete()
        QuestionWrittenResponse.objects.filter(host=2).delete()
        QuestionDragDropResponse.objects.filter(host=2).delete()
        response = self.client.get(self.export_url)
        csv_content = response.content.decode("utf-8").splitlines()
        self.assertEqual(len(csv_content), 1)

    def test_csv_headers(self):
        response = self.client.get(self.export_url)
        csv_content = response.content.decode("utf-8").splitlines()
        self.assertEqual(csv_content[0], "Question Text,Username,User Answer,Correct")

    def test_export_csv_as_student(self):
        self.client.force_login(self.student)
        response = self.client.get(self.export_url)
        self.assertEqual(response.status_code, 403)

    def test_empty_csv(self):
        QuestionMCQResponse.objects.filter(host=self.teacher).delete()
        QuestionWrittenResponse.objects.filter(host=self.teacher).delete()
        QuestionDragDropResponse.objects.filter(host=self.teacher).delete()
        response = self.client.get(self.export_url)
        csv_content = response.content.decode("utf-8").splitlines()
        self.assertEqual(len(csv_content), 1)

    def test_csv_multiple_correct_answers(self):
        mcq = MultipleChoiceQuestion.objects.create(
            quiz=self.quiz,
            text="Select even numbers",
            option_1="1",
            option_2="2",
            option_3="3",
            option_4="4",
            is_correct_option_2=True,
            is_correct_option_4=True
        )
        
        QuestionMCQResponse.objects.create(
            user="johndoe",
            question=mcq,
            response="2",
            host=self.teacher,
            is_correct=True  
        )
        QuestionMCQResponse.objects.create(
            user="bobdoe",
            question=mcq,
            response="4",
            host=self.teacher,
            is_correct=True
        )

        response = self.client.get(self.export_url)
        csv_content = response.content.decode("utf-8")
        
        self.assertIn("Select even numbers,johndoe,2,Yes", csv_content)
        self.assertIn("Select even numbers,bobdoe,4,Yes", csv_content)

    def test_written_question_in_csv(self):
        written_question = WrittenQuestion.objects.create(
            quiz=self.quiz,
            text="Explain gravity"
        )
        
        QuestionWrittenResponse.objects.create(
            user=self.student.username,
            question=written_question,
            response="Force attracting objects",
            host=self.teacher,  
            is_correct=True  
        )

        response = self.client.get(self.export_url)
        csv_content = response.content.decode("utf-8")
        self.assertIn("Explain gravity,johndoe,Force attracting objects,Yes", csv_content)
        
    def test_csv_multiple_correct_answers(self):
        mcq = MultipleChoiceQuestion.objects.create(
            quiz=self.quiz,
            text="Select even numbers",
            option_1="1",
            option_2="2",
            option_3="3",
            option_4="4",
            is_correct_option_2=True,
            is_correct_option_4=True
        )
        
        QuestionMCQResponse.objects.create(
            user="johndoe",
            question=mcq,
            response="2",
            host=self.teacher,
            is_correct=True  
        )
        QuestionMCQResponse.objects.create(
            user="bobdoe",
            question=mcq,
            response="4",
            host=self.teacher,
            is_correct=True
        )

        response = self.client.get(self.export_url)
        csv_content = response.content.decode("utf-8")
        
        self.assertIn("Select even numbers,johndoe,2,Yes", csv_content)
        self.assertIn("Select even numbers,bobdoe,4,Yes", csv_content)

    def test_written_question_in_csv(self):
        written_question = WrittenQuestion.objects.create(
            quiz=self.quiz,
            text="Explain gravity"
        )
        
        QuestionWrittenResponse.objects.create(
            user=self.student.username,
            question=written_question,
            response="Force attracting objects",
            host=self.teacher,
            is_correct=True  
        )

        response = self.client.get(self.export_url)
        csv_content = response.content.decode("utf-8")
        self.assertIn("Explain gravity,johndoe,Force attracting objects,Yes", csv_content)