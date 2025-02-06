from django.test import TestCase
from django.urls import reverse
from polls.forms import PollMonkeyPasswordChangeForm
from polls.models import User

class PasswordViewTest(TestCase):

    fixtures = ['polls/tests/fixtures/default_users.json']

    def setUp(self):
        self.user = User.objects.get(username='johndoe')
        self.url = reverse('changePassword')
        self.form_input = {
            'old_password': 'Password123@',
            'new_password1': 'Tqbfjotld123@', # The quick brown fox jumps over the lazy dog
            'new_password2': 'Tqbfjotld123@'
        }

    def test_password_url(self):
        self.assertEqual(self.url, '/password/')

    def test_get_password(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'passwordChange.html')
        form = response.context['form']
        self.assertIsInstance(form, PollMonkeyPasswordChangeForm)
        self.assertEqual(form.user, self.user)

    def test_get_password_unauthenticated(self):
        redirect_url = f'/accounts/login/?next={self.url}'
        response = self.client.get(self.url)
        self.assertRedirects(response, redirect_url, status_code=302, target_status_code=200)
    
    def test_post_password_successful(self):
        self.client.force_login(self.user)
        before_count = User.objects.count()
        response = self.client.post(self.url, self.form_input, follow=True)
        after_count = User.objects.count()
        self.assertEqual(before_count, after_count)
        response_url = reverse('login')
        self.assertRedirects(response, response_url, status_code=302, target_status_code=200)
        self.assertTemplateUsed(response, 'login.html')
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(self.form_input['new_password1']))

    def test_post_password_unsuccessful(self):
        self.client.force_login(self.user)
        before_count = User.objects.count()
        response = self.client.post(self.url, {}, follow=True)
        after_count = User.objects.count()
        self.assertEqual(before_count, after_count)
        self.assertTemplateUsed(response, 'passwordChange.html')
        form = response.context['form']
        self.assertIsInstance(form, PollMonkeyPasswordChangeForm)
        self.assertEqual(form.user, self.user)
        self.assertFalse(self.user.check_password(self.form_input['new_password1']))
        self.assertEqual(form.errors, {
            'old_password': ['This field is required.'],
            'new_password1': ['This field is required.'],
            'new_password2': ['This field is required.'],
        })

