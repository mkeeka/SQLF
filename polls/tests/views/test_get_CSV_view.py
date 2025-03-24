from django.test import TestCase
from django.urls import reverse
from django.contrib.messages import get_messages
from polls.models import User, Quiz, QuestionResponse
from polls.models.QuestionResponse import QuestionResponse
from polls.models.Quiz import MultipleChoiceQuestion, WrittenQuestion, DragDropQuestion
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
        
    def test_empty_csv(self):
        QuestionMCQResponse.objects.filter(host=self.teacher).delete()
        QuestionWrittenResponse.objects.filter(host=self.teacher).delete()
        QuestionDragDropResponse.objects.filter(host=self.teacher).delete()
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

    def test_csv_content_disposition(self):
        response = self.client.get(self.export_url)
        self.assertTrue('Content-Disposition' in response)
        self.assertTrue(f'attachment; filename="{self.quiz.title}_result.csv"' in response['Content-Disposition'])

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
            response="2",  # This is stored as the option number, not the value
            host=self.teacher,
            is_correct=True,
            quiz=self.quiz  
        )
        QuestionMCQResponse.objects.create(
            user="bobdoe",
            question=mcq,
            response="4",
            host=self.teacher,
            is_correct=True,
            quiz=self.quiz
        )

        response = self.client.get(self.export_url)
        csv_content = response.content.decode("utf-8")
        
        # Test that the responses are correctly translated from number to text value
        self.assertIn("Select even numbers,johndoe,2,Yes", csv_content)
        self.assertIn("Select even numbers,bobdoe,4,Yes", csv_content)

    def test_mcq_invalid_choice_out_of_range(self):
        mcq = MultipleChoiceQuestion.objects.create(
            quiz=self.quiz,
            text="Choose an option",
            option_1="Option 1",
            option_2="Option 2",
            option_3="Option 3",
            option_4="Option 4",
            is_correct_option_1=True
        )
        
        # Create a response with an out-of-range index
        QuestionMCQResponse.objects.create(
            user="johndoe",
            question=mcq,
            response="5",  # Out of range (options are 1-4)
            host=self.teacher,
            is_correct=False,
            quiz=self.quiz
        )

        response = self.client.get(self.export_url)
        csv_content = response.content.decode("utf-8")
        
        # Test that "Invalid Choice" is shown for out-of-range responses
        self.assertIn("Choose an option,johndoe,Invalid Choice,No", csv_content)

    def test_mcq_invalid_choice_non_numeric(self):
        mcq = MultipleChoiceQuestion.objects.create(
            quiz=self.quiz,
            text="Choose an option",
            option_1="Option 1",
            option_2="Option 2",
            option_3="Option 3",
            option_4="Option 4",
            is_correct_option_1=True
        )
        
        # Create a response with a non-numeric value
        QuestionMCQResponse.objects.create(
            user="johndoe",
            question=mcq,
            response="invalid",  # Non-numeric
            host=self.teacher,
            is_correct=False,
            quiz=self.quiz
        )

        response = self.client.get(self.export_url)
        csv_content = response.content.decode("utf-8")
        
        # Test that "Invalid Choice" is shown for non-numeric responses
        self.assertIn("Choose an option,johndoe,Invalid Choice,No", csv_content)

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
            is_correct=True,
            quiz=self.quiz
        )

        response = self.client.get(self.export_url)
        csv_content = response.content.decode("utf-8")
        self.assertIn("Explain gravity,johndoe,Force attracting objects,Yes", csv_content)


    def test_quiz_not_found(self):
        non_existent_id = 9999  # Assuming this ID doesn't exist
        url = reverse("export_quiz_csv", kwargs={"quiz_id": non_existent_id})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('home'))
        
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), "Quiz not found!")
    
    def test_drag_drop_question_in_csv(self):
        drag_drop_question = DragDropQuestion.objects.create(
            quiz=self.quiz,
            text="Test for ___ and ___ questions",
            correct_answer="drag,drop",
            draggable_words=["drag", "drop"]
        )
        
        QuestionDragDropResponse.objects.create(
            user="testUser",
            question=drag_drop_question,
            response="Test for drag and drop questions",
            host=self.teacher,
            is_correct=True,
            quiz=self.quiz
        )


        response = self.client.get(self.export_url)
        csv_content = response.content.decode("utf-8")
        self.assertIn("Test for ___ and ___ questions,testUser,Test for drag and drop questions,Yes", csv_content)