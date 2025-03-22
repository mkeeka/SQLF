from django.test import TestCase
from django.urls import reverse

class RunQuizButtonsViewTestCase(TestCase):
    
    def test_run_quiz_buttons_view(self):
        response = self.client.get(reverse('runQuizButtons'))
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'webSockets/quizButtons.html')
    
    def test_run_quiz_buttons_accessible_without_login(self):
        self.client.logout()
        
        response = self.client.get(reverse('runQuizButtons'))
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'webSockets/quizButtons.html')