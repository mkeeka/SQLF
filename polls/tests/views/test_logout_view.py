from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model

class LogoutViewTestCase(TestCase):
    fixtures = [
        "polls/tests/fixtures/default_users.json",
    ]
    
    def setUp(self):
        self.User = get_user_model()
        self.user = self.User.objects.get(pk=1)
    
    def test_logout_view(self):
        self.client.force_login(self.user)
        
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['user'].is_authenticated)
        
        response = self.client.get(reverse('logout'))
        
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('home'))
        
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['user'].is_authenticated)
    
    def test_logout_view_unauthenticated(self):
        self.client.logout()
     
        response = self.client.get(reverse('logout'))

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('home'))