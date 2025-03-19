from django.test import TestCase
from django.urls import reverse
from polls.models import User, Quiz

class SearchQuizzesTest(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
        "polls/tests/fixtures/default_quizzes.json",
    ]
    
    def setUp(self):
        self.search_url = reverse('searchQuizzes')
        self.teacher = User.objects.get(username='janedoe')
        self.student = User.objects.get(username='johndoe')
        
        # Login with force_login to avoid password issues with hashed passwords in fixtures
        self.client.force_login(self.teacher)

    
    def test_teacher_required(self):
        self.client.logout()
        self.client.force_login(self.student)
        
        response = self.client.get(self.search_url)
        self.assertEqual(response.status_code, 403)  # Forbidden
    
    def test_get_with_empty_search(self):
        response = self.client.get(self.search_url)
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'searchQuiz.html')
        
        # Verify all quizzes are returned
        page_object = response.context['page_object']
        self.assertEqual(page_object.paginator.count, 3)  # 3 quizzes in fixtures
        self.assertEqual(response.context['query'], '')
    
    def test_get_with_search_query(self):
        response = self.client.get(self.search_url, {'quizSearch': 'Test'})
        
        self.assertEqual(response.status_code, 200)
        
        page_object = response.context['page_object']
        self.assertEqual(page_object.paginator.count, 1)  # Only "Test Quiz" should match
        self.assertEqual(page_object.object_list[0].title, 'Test Quiz')
        self.assertEqual(response.context['query'], 'Test')
    
    def test_case_insensitive_search(self):
        # Make sure we're logged in
        self.client.force_login(self.teacher)
        
        # Check if MCQ Quiz exists in the database
        self.assertTrue(Quiz.objects.filter(title__icontains='mcq').exists())
        
        response = self.client.get(self.search_url, {'quizSearch': 'mcq'})
        
        self.assertEqual(response.status_code, 200)
        
        page_object = response.context['page_object']
        self.assertEqual(page_object.paginator.count, 1)
        self.assertEqual(page_object.object_list[0].title, 'MCQ Quiz')
    
    def test_whitespace_stripping(self):
        response = self.client.get(self.search_url, {'quizSearch': '  Sample  '})
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['query'], 'Sample')
        
        page_object = response.context['page_object']
        self.assertEqual(page_object.paginator.count, 1)
        self.assertEqual(page_object.object_list[0].title, 'Sample Quiz')
    
    def test_pagination(self):
        # Create additional quizzes to trigger pagination
        teacher = User.objects.get(pk=2)
        for i in range(20):
            Quiz.objects.create(
                title=f'Additional Quiz {i}',
                description=f'Description for quiz {i}',
                subject='OTHER',
                created_by=teacher,
                hits=i
            )
        
        # Test first page
        response = self.client.get(self.search_url)
        
        self.assertEqual(response.status_code, 200)
        page_object = response.context['page_object']
        self.assertEqual(len(page_object.object_list), 18)  # QUIZZES_PER_PAGE = 18
        self.assertEqual(page_object.number, 1)
        
        # Test second page
        response = self.client.get(self.search_url, {'page': 2})
        
        self.assertEqual(response.status_code, 200)
        page_object = response.context['page_object']
        self.assertEqual(page_object.number, 2)
        self.assertEqual(len(page_object.object_list), 23 - 18)  # Total 23 quizzes (3 from fixtures + 20 created)
    
    def test_invalid_page_number(self):
        response = self.client.get(self.search_url, {'page': 'invalid'})
        
        self.assertEqual(response.status_code, 200)
        page_object = response.context['page_object']
        self.assertEqual(page_object.number, 1)  # Should default to page 1
    
    def test_out_of_range_page_number(self):
        response = self.client.get(self.search_url, {'page': 999})
        
        self.assertEqual(response.status_code, 200)
        page_object = response.context['page_object']
        self.assertEqual(page_object.number, 1)  # Should show page 1 since there's only 1 page
    
    def test_context_data(self):
        # Update hit counts to test ordering
        quiz1 = Quiz.objects.get(pk=1)
        quiz1.hits = 10
        quiz1.save()
        
        quiz2 = Quiz.objects.get(pk=2)
        quiz2.hits = 5
        quiz2.save()
        
        quiz3 = Quiz.objects.get(pk=3)
        quiz3.hits = 15
        quiz3.save()
        
        response = self.client.get(self.search_url)
        
        self.assertEqual(response.status_code, 200)
        self.assertIn('page_object', response.context)
        self.assertIn('quiz_all', response.context)
        self.assertIn('quiz_user', response.context)
        self.assertIn('query', response.context)
        
        # Check top quizzes are ordered by hits
        top_quizzes = list(response.context['quiz_all'])
        self.assertEqual(top_quizzes[0].hits, 15)  # The quiz with most hits
        self.assertEqual(top_quizzes[1].hits, 10)
        self.assertEqual(top_quizzes[2].hits, 5)
        
        # Check user quizzes are from the logged-in user
        user_quizzes = list(response.context['quiz_user'])
        self.assertEqual(len(user_quizzes), 3)  # All quizzes in fixtures are created by janedoe (pk=2)
        for quiz in user_quizzes:
            self.assertEqual(quiz.created_by_id, 2)