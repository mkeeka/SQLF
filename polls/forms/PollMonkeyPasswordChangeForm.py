from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import get_user_model

class PollMonkeyPasswordChangeForm(PasswordChangeForm):
    class Meta:
        model = get_user_model()
        fields = ('old_password', 'new_password1', 'new_password2')
