from django.test import TestCase
from django import forms
from polls.forms import PollMonkeyUserCreationForm
from polls.models import User

class SignupFormTest(TestCase):
    
    fixtures = [
        'polls/tests/fixtures/default_users.json'
    ]

    def setUp(self):
        self.form_data = {
            'username': 'potus46',
            'first_name': 'joe',
            'last_name': 'biden',
            'email': 'joe.biden@whitehouse.gov',
            'password1': 'Tqbfjotld123@', # The quick brown fox jumps over the lazy dog
            'password2' : 'Tqbfjotld123@',
            'is_teacher': True
        }

    def test_form_has_necessary_fields(self):
        form = PollMonkeyUserCreationForm()
        self.assertIn('username', form.fields)
        self.assertIn('first_name', form.fields)
        self.assertIn('last_name', form.fields)
        self.assertIn('email', form.fields)
        self.assertIn('password1', form.fields)
        self.assertIn('password2', form.fields)
        self.assertIn('is_teacher', form.fields)
        self.assertTrue(isinstance(form.fields['username'], forms.CharField))
        self.assertTrue(isinstance(form.fields['first_name'], forms.CharField))
        self.assertTrue(isinstance(form.fields['last_name'], forms.CharField))
        self.assertTrue(isinstance(form.fields['email'], forms.EmailField))
        self.assertTrue(isinstance(form.fields['password1'], forms.CharField))
        self.assertTrue(isinstance(form.fields['password2'], forms.CharField))
        self.assertTrue(isinstance(form.fields['is_teacher'], forms.BooleanField))

    def test_valid_form(self):
        form = PollMonkeyUserCreationForm(data=self.form_data)
        self.assertTrue(form.is_valid())

    def test_invalid_form(self):
        self.form_data['username'] = 'janedoe'
        form = PollMonkeyUserCreationForm(data=self.form_data)
        self.assertFalse(form.is_valid())

    def test_form_save(self):
        before_count = User.objects.count()
        form = PollMonkeyUserCreationForm(data=self.form_data)
        self.assertTrue(form.is_valid())
        user = form.save()
        after_count = User.objects.count()
        self.assertEqual(before_count + 1, after_count)
        self.assertEqual(user.username, 'potus46')
        self.assertEqual(user.first_name, 'joe')
        self.assertEqual(user.last_name, 'biden')
        self.assertEqual(user.email, 'joe.biden@whitehouse.gov')
        self.assertTrue(user.check_password('Tqbfjotld123@'))
        self.assertTrue(user.role, User.Role.TEACHER)
