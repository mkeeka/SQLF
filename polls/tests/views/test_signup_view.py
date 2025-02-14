from django.test import TestCase
from django.urls import reverse
from polls.forms import PollMonkeyUserCreationForm
from polls.models import User

class SignupViewTest(TestCase):

    def setUp(self):
        self.url = reverse('signup')
        self.form_input = {
            'first_name': 'Joe',
            'last_name': 'Biden',
            'email': 'joe.biden@whitehouse.gov',
            'username': 'potus46',
            'password1': 'Tqbfjotld123@', #The quick brown fox jumps over the lazy dog
            'password2': 'Tqbfjotld123@',
            'is_teacher': True,
        }

    def test_signup_url(self):
        self.assertEqual(self.url, '/signup/')

    def test_get_signup(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'signup.html')
        form = response.context['form']
        self.assertIsInstance(form, PollMonkeyUserCreationForm)

    def test_post_signup_successful(self):
        before_count = User.objects.count()
        response = self.client.post(self.url, self.form_input, follow=True)
        after_count = User.objects.count()
        self.assertEqual(before_count + 1, after_count)
        response_url = reverse('home')
        self.assertRedirects(response, response_url, status_code=302, target_status_code=200)
        self.assertTemplateUsed(response, 'home.html')
        user = User.objects.get(username=self.form_input['username'])
        self.assertEqual(user.first_name, self.form_input['first_name'])
        self.assertEqual(user.last_name, self.form_input['last_name'])
        self.assertEqual(user.email, self.form_input['email'])
        self.assertTrue(user.check_password(self.form_input['password1']))
        self.assertEqual(user.role, User.Role.TEACHER)

    def test_post_signup_unsuccessful(self):
        before_count = User.objects.count()
        response = self.client.post(self.url, {}, follow=True)
        after_count = User.objects.count()
        self.assertEqual(before_count, after_count)
        self.assertTemplateUsed(response, 'signup.html')
        form = response.context['form']
        self.assertIsInstance(form, PollMonkeyUserCreationForm)
        self.assertEqual(form.errors, {
            'first_name': ['This field is required.'],
            'last_name': ['This field is required.'],
            'email': ['This field is required.'],
            'username': ['This field is required.'],
            'password1': ['This field is required.'],
            'password2': ['This field is required.'],
        }) 
