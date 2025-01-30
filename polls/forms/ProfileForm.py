from django import forms
from polls.models import User

class ProfileForm(forms.ModelForm):
    """Form for users to update their profile."""
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'email']
        labels = {
            'first_name': 'First name',
            'last_name': 'Last name',
            'username': 'Username',
            'email': 'Email',
        }
        error_messages = {
            'first_name': {
                'required': 'First name is required.',
                'max_length': 'First name must not exceed 50 characters.'
            },
            'last_name': {
                'required': 'Last name is required.',
                'max_length': 'Last name must not exceed 50 characters.'
            },
            'username': {
                'required': 'Username is required.',
                'max_length': 'Username must not exceed 50 characters.'
            },
            'email': {
                'required': 'Email is required.',
                'invalid': 'Enter a valid email address.'
            }
        }
