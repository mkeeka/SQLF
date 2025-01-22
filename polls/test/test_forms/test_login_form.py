from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse

class LoginFormTest(TestCase):
    def test_login_form(self):
        req = self.client.get(reverse('login'))
        self.assertEqual(req.status_code, 200)
        self.assertTemplateUsed(req, 'login.html')

    def test_login_form_post(self):
        test_user = User.objects.create_user(username='testuser', password='Password12345')
        req = self.client.post(reverse('login'), {'username': 'testuser', 'password': 'Password12345'})
        print(f"req.status_code: {req.status_code}")
        self.assertEqual(req.status_code, 302)
