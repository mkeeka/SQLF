from django import forms
from django.test import TestCase
from polls.forms import PollMonkeyPasswordChangeForm
from polls.models import User

class PollMonkeyPasswordChangeFormTest(TestCase):

    fixtures = [
        'polls/tests/fixtures/default_users.json'
    ]

    def setUp(self):
        self.form_data = {
            'old_password': 'Password123@',
            'new_password1': 'Tqbfjotld123@', # The quick brown fox jumps over the lazy dog
            'new_password2': 'Tqbfjotld123@'
        }
        self.user = User.objects.get(username='johndoe')

    def test_form_has_necessary_fields(self):
        form = PollMonkeyPasswordChangeForm(user=self.user)
        self.assertIn('old_password', form.fields)
        self.assertIn('new_password1', form.fields)
        self.assertIn('new_password2', form.fields)
        self.assertTrue(isinstance(form.fields['old_password'], forms.CharField))
        self.assertTrue(isinstance(form.fields['new_password1'], forms.CharField))
        self.assertTrue(isinstance(form.fields['new_password2'], forms.CharField))

    def test_valid_form(self):
        form = PollMonkeyPasswordChangeForm(data=self.form_data, user=self.user)
        self.assertTrue(form.is_valid())

    def test_invalid_form(self):
        self.form_data['new_password2'] = 'Password123@'
        form = PollMonkeyPasswordChangeForm(data=self.form_data, user=self.user)
        self.assertFalse(form.is_valid())

    def test_form_save(self):
        user = User.objects.get(username='johndoe')
        before_count = User.objects.count()
        form = PollMonkeyPasswordChangeForm(data=self.form_data, user=self.user)
        self.assertTrue(form.is_valid())
        form.save()
        after_count = User.objects.count()
        self.assertEqual(before_count, after_count)
        user.refresh_from_db()
        self.assertFalse(user.check_password(self.form_data['old_password']))
        self.assertTrue(user.check_password(self.form_data['new_password1']))
        self.assertTrue(user.check_password(self.form_data['new_password2']))
