from django.test import TestCase
from django.urls import reverse
from django.contrib.messages import get_messages
from polls.models import User, Quiz, MultipleChoiceQuestion, DragDropQuestion, WrittenQuestion
from polls.forms import MultipleChoiceQuestionForm, DragDropQuestionForm, WrittenQuestionForm


class AddQuestionsViewTestCase(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
        "polls/tests/fixtures/default_quizzes.json",
    ]

    def setUp(self):
        self.teacher = User.objects.get(pk=2)
        self.student = User.objects.get(pk=1)
        self.quiz = Quiz.objects.get(pk=2)
        self.student_quiz = Quiz.objects.get(pk=1)
        self.client.force_login(self.teacher)
        self.url = reverse("add_question", kwargs={"quiz_id": self.quiz.id, "question_type": "MCQ"})

    def test_dispatch_as_owner(self):
        """Test dispatch method allows quiz owner access"""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "add-questions.html")

    def test_dispatch_as_non_owner(self):
        """Test dispatch method redirects non-owner with error message"""
        self.client.force_login(self.student)
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse("home"))
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(str(messages[0]), "You are not allowed to add questions to this quiz!")


    def test_get_with_mcq_question_type(self):
        """Test get method with MCQ question type"""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "add-questions.html")
        self.assertIsInstance(response.context['question_form'], MultipleChoiceQuestionForm)
        self.assertEqual(response.context['quiz'], self.quiz)
        self.assertEqual(response.context['question_type'], "MCQ")

    def test_get_with_drag_drop_question_type(self):
        """Test get method with DRAG_DROP question type"""
        url = reverse("add_question", kwargs={"quiz_id": self.quiz.id, "question_type": "DRAG_DROP"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "add-questions.html")
        self.assertIsInstance(response.context['question_form'], DragDropQuestionForm)
        self.assertEqual(response.context['question_type'], "DRAG_DROP")

    def test_get_with_written_question_type(self):
        """Test get method with WRITTEN question type"""
        url = reverse("add_question", kwargs={"quiz_id": self.quiz.id, "question_type": "WRITTEN"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "add-questions.html")
        self.assertIsInstance(response.context['question_form'], WrittenQuestionForm)
        self.assertEqual(response.context['question_type'], "WRITTEN")

    def test_get_with_invalid_question_type(self):
        """Test get method with invalid question type raises ValueError"""
        url = reverse("add_question", kwargs={"quiz_id": self.quiz.id, "question_type": "INVALID"})
        with self.assertRaises(ValueError):
            self.client.get(url)

    def test_post_valid_mcq_form_add_another(self):
        """Test post method with valid MCQ form and add_another option"""
        data = {
            "text": "Test MCQ question",
            "option_1": "Option 1",
            "option_2": "Option 2",
            "option_3": "Option 3",
            "option_4": "Option 4",
            "is_correct_option_1": True,
            "is_correct_option_2": False,
            "is_correct_option_3": False,
            "is_correct_option_4": False,
            "add_another": "Add Another Question"
        }
        response = self.client.post(self.url, data)
        self.assertRedirects(response, reverse("select_question_type", kwargs={"quiz_id": self.quiz.id}))
        
        # Verify question was created
        self.assertTrue(MultipleChoiceQuestion.objects.filter(text="Test MCQ question").exists())
        question = MultipleChoiceQuestion.objects.get(text="Test MCQ question")
        self.assertEqual(question.quiz, self.quiz)
        
        # Verify success message
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(str(messages[0]), "Question added successfully!")

    def test_post_valid_mcq_form_finish(self):
        """Test post method with valid MCQ form and finish option"""
        data = {
            "text": "Test MCQ question",
            "option_1": "Option 1",
            "option_2": "Option 2",
            "option_3": "Option 3",
            "option_4": "Option 4",
            "is_correct_option_1": True,
            "is_correct_option_2": False,
            "is_correct_option_3": False,
            "is_correct_option_4": False,
        }
        response = self.client.post(self.url, data)
        self.assertRedirects(response, reverse("quizDetails", kwargs={"quiz_id": self.quiz.id}))
        
        # Verify question was created
        self.assertTrue(MultipleChoiceQuestion.objects.filter(text="Test MCQ question").exists())
        question = MultipleChoiceQuestion.objects.get(text="Test MCQ question")
        self.assertEqual(question.quiz, self.quiz)
        
        # Verify success message
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(str(messages[0]), "Quiz saved successfully!")

    def test_post_invalid_mcq_form(self):
        """Test post method with invalid MCQ form"""
        data = {
            "text": "",  # Empty required field
            "option_1": "Option 1",
            "option_2": "Option 2",
            "option_3": "Option 3",
            "option_4": "Option 4",
            "is_correct_option_1": True
        }
        response = self.client.post(self.url, data)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "add-questions.html")
        self.assertFormError(response.context["question_form"], "text", "This field is required.")

    def test_post_valid_drag_drop_form_add_another(self):
        """Test post method with valid DragDrop form and add_another option"""
        url = reverse("add_question", kwargs={"quiz_id": self.quiz.id, "question_type": "DRAG_DROP"})
        data = {
            "text": "Test drag and drop question",
            "draggable_words_field": "word1\nword2\nword3",
            "correct_answer_field": "This is the correct answer",
            "add_another": "Add Another Question"
        }
        response = self.client.post(url, data)
        self.assertRedirects(response, reverse("select_question_type", kwargs={"quiz_id": self.quiz.id}))
        
        # Verify question was created
        question = DragDropQuestion.objects.get(text="Test drag and drop question")
        self.assertEqual(question.quiz, self.quiz)
        self.assertEqual(question.draggable_words, ["word1", "word2", "word3"])
        self.assertEqual(question.correct_answer, "This is the correct answer")
        
        # Verify success message
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(str(messages[0]), "Question added successfully!")

    def test_post_valid_drag_drop_form_finish(self):
        """Test post method with valid DragDrop form and finish option"""
        url = reverse("add_question", kwargs={"quiz_id": self.quiz.id, "question_type": "DRAG_DROP"})
        data = {
            "text": "Test drag and drop question",
            "draggable_words_field": "word1\nword2\nword3",
            "correct_answer_field": "This is the correct answer",
        }
        response = self.client.post(url, data)
        self.assertRedirects(response, reverse("quizDetails", kwargs={"quiz_id": self.quiz.id}))
        
        # Verify question was created
        question = DragDropQuestion.objects.get(text="Test drag and drop question")
        self.assertEqual(question.quiz, self.quiz)
        self.assertEqual(question.draggable_words, ["word1", "word2", "word3"])
        self.assertEqual(question.correct_answer, "This is the correct answer")
        
        # Verify success message
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(str(messages[0]), "Quiz saved successfully!")

    def test_post_invalid_drag_drop_form(self):
        """Test post method with invalid DragDrop form"""
        url = reverse("add_question", kwargs={"quiz_id": self.quiz.id, "question_type": "DRAG_DROP"})
        data = {
            "text": "Test drag and drop question",
            "draggable_words_field": "",  # Empty required field
            "correct_answer_field": "This is the correct answer",
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "add-questions.html")
        # Test will detect the validation error
        self.assertContains(response, "You must provide at least one draggable word.")

    def test_post_valid_written_form_add_another(self):
        """Test post method with valid Written form and add_another option"""
        url = reverse("add_question", kwargs={"quiz_id": self.quiz.id, "question_type": "WRITTEN"})
        data = {
            "text": "Test written question",
            "add_another": "Add Another Question"
        }
        response = self.client.post(url, data)
        self.assertRedirects(response, reverse("select_question_type", kwargs={"quiz_id": self.quiz.id}))
        
        # Verify question was created
        self.assertTrue(WrittenQuestion.objects.filter(text="Test written question").exists())
        question = WrittenQuestion.objects.get(text="Test written question")
        self.assertEqual(question.quiz, self.quiz)
        
        # Verify success message
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(str(messages[0]), "Question added successfully!")

    def test_post_valid_written_form_finish(self):
        """Test post method with valid Written form and finish option"""
        url = reverse("add_question", kwargs={"quiz_id": self.quiz.id, "question_type": "WRITTEN"})
        data = {
            "text": "Test written question",
        }
        response = self.client.post(url, data)
        self.assertRedirects(response, reverse("quizDetails", kwargs={"quiz_id": self.quiz.id}))
        
        # Verify question was created
        self.assertTrue(WrittenQuestion.objects.filter(text="Test written question").exists())
        question = WrittenQuestion.objects.get(text="Test written question")
        self.assertEqual(question.quiz, self.quiz)
        
        # Verify success message
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(str(messages[0]), "Quiz saved successfully!")

    def test_post_invalid_written_form(self):
        """Test post method with invalid Written form"""
        url = reverse("add_question", kwargs={"quiz_id": self.quiz.id, "question_type": "WRITTEN"})
        data = {
            "text": "",
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "add-questions.html")
        self.assertFormError(response.context["question_form"], "text", "This field is required.")

    def test_get_form_for_type_all_types(self):
        """Test the _get_form_for_type helper method with all question types"""
        # Create an instance of the view
        from polls.views import AddQuestionsView
        view = AddQuestionsView()
        
        # Test MCQ form
        form = view._get_form_for_type("MCQ", quiz=self.quiz)
        self.assertIsInstance(form, MultipleChoiceQuestionForm)
        self.assertEqual(form.instance.question_type, "MCQ")
        self.assertEqual(form.instance.quiz, self.quiz)
        
        # Test DRAG_DROP form
        form = view._get_form_for_type("DRAG_DROP", quiz=self.quiz)
        self.assertIsInstance(form, DragDropQuestionForm)
        self.assertEqual(form.instance.question_type, "DRAG_DROP")
        self.assertEqual(form.instance.quiz, self.quiz)
        
        # Test WRITTEN form
        form = view._get_form_for_type("WRITTEN", quiz=self.quiz)
        self.assertIsInstance(form, WrittenQuestionForm)
        self.assertEqual(form.instance.question_type, "WRITTEN")
        self.assertEqual(form.instance.quiz, self.quiz)
        
        # Test invalid type
        with self.assertRaises(ValueError):
            view._get_form_for_type("INVALID", quiz=self.quiz)
    
    def test_get_form_for_type_with_data(self):
        """Test the _get_form_for_type helper method with form data"""
        # Create an instance of the view
        from polls.views import AddQuestionsView
        view = AddQuestionsView()
        
        # Test with data
        data = {
            "text": "Test MCQ question",
            "option_1": "Option 1",
            "option_2": "Option 2",
            "option_3": "Option 3",
            "option_4": "Option 4",
            "is_correct_option_1": True,
        }
        form = view._get_form_for_type("MCQ", data=data, quiz=self.quiz)
        self.assertIsInstance(form, MultipleChoiceQuestionForm)
        self.assertTrue(form.is_bound)  # Form is bound to data
        self.assertEqual(form.data["text"], "Test MCQ question")