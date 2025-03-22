from django.test import TestCase
from django.urls import reverse
from django.conf import settings
import json
import polls.views as views

class QuizRoomViewTestCase(TestCase):
    
    def setUp(self):
        if hasattr(views, 'authorisedHosts'):
            views.authorisedHosts = []
        
        views.authorisedHosts.extend(['host1', 'host2', 'host3'])
    
    def test_quiz_room_view(self):
        hostName = 'host1'
        response = self.client.get(reverse('quizRoom', kwargs={'hostName': hostName}))
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'webSockets/quizRoom.html')
    
    def test_quiz_room_context_variables(self):
        hostName = 'host2'
        response = self.client.get(reverse('quizRoom', kwargs={'hostName': hostName}))
        
        self.assertEqual(response.context['hostName'], hostName)
        self.assertEqual(response.context['environment'], settings.ENVIRONMENT)
        
        authorised_hosts_json = response.context['authorisedHosts']
        authorised_hosts = json.loads(authorised_hosts_json)
        self.assertEqual(authorised_hosts, views.authorisedHosts)
    
    def test_quiz_room_nonexistent_host(self):
        hostName = 'nonexistent_host'
        response = self.client.get(reverse('quizRoom', kwargs={'hostName': hostName}))
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'webSockets/quizRoom.html')
        self.assertEqual(response.context['hostName'], hostName)
    
    def test_quiz_room_accessible_without_login(self):
        self.client.logout()
        
        hostName = 'host3'
        response = self.client.get(reverse('quizRoom', kwargs={'hostName': hostName}))
        
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'webSockets/quizRoom.html')