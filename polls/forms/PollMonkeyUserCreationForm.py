from django import forms
from django.contrib.auth.forms import UserCreationForm
from polls.models import User

class PollMonkeyUserCreationForm(UserCreationForm):
    
    is_teacher = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input", "role": "switch"}),
        label="Register as Teacher",
    )

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'username', 'password1', 'password2', 'is_teacher')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.TEACHER if self.cleaned_data["is_teacher"] else User.Role.STUDENT
        if commit:
            user.save()
        return user
