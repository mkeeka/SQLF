from django.test import TestCase
from django.urls import reverse
from polls.forms import ProfileForm
from polls.models import User

class ProfileViewTest(TestCase):

    def setUp(self):
        self.user = User.objects.get(username='johndoe')
        self.url = reverse('editProfile')
        self.form_input = {
            'first_name': 'John',
            'last_name': 'Doe',
            'username': 'johndoe1',
            'email': 'johndoe1@example.org',
        }

    fixtures = ['polls/tests/fixtures/default_users.json']

    def test_profile_url(self):
        self.assertEqual(self.url, '/profile/')
        
    def test_get_profile(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'editProfile.html')
        form = response.context['form']
        self.assertIsInstance(form, ProfileForm)
        self.assertEqual(form.instance, self.user)

    def test_get_profile_unauthenticated(self):
        redirect_url = f'/accounts/login/?next={self.url}'
        response = self.client.get(self.url)
        self.assertRedirects(response, redirect_url, status_code=302, target_status_code=200)

    def test_post_profile_successful(self):
        self.client.force_login(self.user)
        before_count = User.objects.count()
        response = self.client.post(self.url, self.form_input, follow=True)
        after_count = User.objects.count()
        self.assertEqual(before_count, after_count)
        response_url = reverse('home')
        self.assertRedirects(response, response_url, status_code=302, target_status_code=200)
        self.assertTemplateUsed(response, 'home.html')
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, self.form_input['first_name'])
        self.assertEqual(self.user.last_name, self.form_input['last_name'])
        self.assertEqual(self.user.username, self.form_input['username'])
        self.assertEqual(self.user.email, self.form_input['email'])

    def test_post_profile_unsuccessful(self):
        self.client.force_login(self.user)
        before_count = User.objects.count()
        response = self.client.post(self.url, {}, follow=True)
        after_count = User.objects.count()
        self.assertEqual(before_count, after_count)
        self.assertTemplateUsed(response, 'editProfile.html')
        form = response.context['form']
        self.assertIsInstance(form, ProfileForm)
        self.assertEqual(form.instance, self.user)
        self.assertEqual(form.errors, {
            'first_name': ['First name is required.'],
            'last_name': ['Last name is required.'],
            'username': ['Username is required.'],
            'email': ['Email is required.'],
        })

    def test_post_profile_unauthenticated(self):
        redirect_url = f'/accounts/login/?next={self.url}'
        response = self.client.post(self.url, self.form_input)
        self.assertRedirects(response, redirect_url, status_code=302, target_status_code=200)
