from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator

class User(AbstractUser):
    """Model used for user authentication, and team member related information."""
    class Role(models.TextChoices):
        STUDENT = 'student', 'Student'
        TEACHER = 'teacher', 'Teacher'
    
    username = models.CharField(
        max_length=30,
        unique=True,
        validators=[RegexValidator(
            regex=r'^\w{3,}$',
            message='Username must consist of at least three alphanumericals, and must not contain special characters.'
        )]
    )
    first_name = models.CharField(
        max_length=50,
        validators=[RegexValidator(
            regex=r'^\w{2,}$',
            message='First name must consist of at least two alphanumericals, and must not contain special characters.'
        )]
    )
    last_name = models.CharField(
        max_length=50,
        validators=[RegexValidator(
            regex=r'^\w{2,}$',
            message='Last name must consist of at least two alphanumericals, and must not contain special characters.'
        )]
    )
    email = models.EmailField(unique=True, blank=False)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)

    class Meta:
        """Model options."""

        ordering = ['last_name', 'first_name']

    def full_name(self):
        """Return a string containing the user's full name."""

        return f'{self.first_name} {self.last_name}'

    groups = None
    user_permissions = None

class Messages(models.Model):
    host_name = models.CharField(max_length=255)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

class MessageResponse(models.Model):
    question = models.ForeignKey(Messages, related_name='responses', on_delete=models.CASCADE)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)