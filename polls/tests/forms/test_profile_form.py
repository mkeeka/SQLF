from django import forms
from django.test import TestCase
from polls.forms import ProfileForm
from polls.models import User

class ProfileFormTest(TestCase):
    
    fixtures = [
        'polls/tests/fixtures/default_users.json'
    ]

    def setUp(self):
        self.form_data = {
            'first_name': 'John',
            'last_name': 'Doe',
            'username': 'johndoe1',
            'email': 'johndoe1@example.org',
        }

    def test_form_has_necessary_fields(self):
        form = ProfileForm()
        self.assertIn('first_name', form.fields)
        self.assertIn('last_name', form.fields)
        self.assertIn('username', form.fields)
        self.assertIn('email', form.fields)
        self.assertTrue(isinstance(form.fields['first_name'], forms.CharField))
        self.assertTrue(isinstance(form.fields['last_name'], forms.CharField))
        self.assertTrue(isinstance(form.fields['username'], forms.CharField))
        self.assertTrue(isinstance(form.fields['email'], forms.EmailField))

    def test_valid_form(self):
        form = ProfileForm(data=self.form_data)
        self.assertTrue(form.is_valid())

    def test_invalid_form(self):
        self.form_data['username'] = 'janedoe'
        form = ProfileForm(data=self.form_data)
        self.assertFalse(form.is_valid())

    def test_form_save(self):
        user = User.objects.get(username='johndoe')
        self.form_data['first_name'] = 'joe'
        self.form_data['last_name'] = 'biden'
        self.form_data['username'] = 'potus46'
        self.form_data['email'] = 'joe.biden@whitehouse.gov'
        before_count = User.objects.count()
        form = ProfileForm(data=self.form_data, instance=user)
        self.assertTrue(form.is_valid())
        form.save()
        after_count = User.objects.count()
        self.assertEqual(before_count, after_count)
        self.assertEqual(user.first_name, 'joe')
        self.assertEqual(user.last_name, 'biden')
        self.assertEqual(user.username, 'potus46')
        self.assertEqual(user.email, 'joe.biden@whitehouse.gov')
