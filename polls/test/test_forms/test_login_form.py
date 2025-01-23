from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse

class LoginFormTest(TestCase):
    def test_login_form(self):
        req = self.client.get(reverse('login'))
        self.assertEqual(req.status_code, 200)
        self.assertTemplateUsed(req, 'login.html')

    def test_login_form_post(self):
        User.objects.create_user(username='testuser', password='Password12345')
        req = self.client.post(reverse('login'), {'username': 'testuser', 'password': 'Password12345'})
        print(f"req.status_code: {req.status_code}")
        self.assertEqual(req.status_code, 302)
    
    def test_login_form_post_fail(self):
        User.objects.create_user(username='testuser', password='Password12345')
        req = self.client.post(reverse('login'), {'username': 'test', 'password': 'Passord'})
        print(f"req.status_code: {req.status_code}")
        self.assertEqual(req.status_code, 200)
        self.assertTemplateUsed(req, 'login.html')
        form = req.context['form']
        self.assertTrue(form.errors)
        self.assertIn('Please enter a correct username and password. Note that both fields may be case-sensitive.', form.errors['__all__'])