from django.db import models
from django.forms import ValidationError
from polls.models import User
import uuid


class Quiz(models.Model):
    """Model for a quiz."""

    SUBJECTS = [
        ('MATHS', 'Mathematics'),
        ('SCIENCE', 'Science'),
        ('ENGLISH', 'English'),
        ('HISTORY', 'History'),
        ('GEOGRAPHY', 'Geography'),
        ('COMPUTER_SCIENCE', 'Computer Science'),
        ('PHYSICS', 'Physics'),
        ('CHEMISTRY', 'Chemistry'),
        ('BIOLOGY', 'Biology'),
        ('ECONOMICS', 'Economics'),
        ('BUSINESS', 'Business Studies'),
        ('ACCOUNTING', 'Accounting'),
        ('ART', 'Art'),
        ('MUSIC', 'Music'),
        ('PE', 'Physical Education'),
        ('OTHER', 'Other'),
    ]
    
    title = models.CharField(max_length=200, unique=True)
    description = models.TextField(blank=True, null=True)
    subject = models.CharField(max_length=200, choices=SUBJECTS, default='OTHER')
    created_by = models.ForeignKey(
        User, on_delete=models.CASCADE, limit_choices_to={'role': 'teacher'}
    )
    created_at = models.DateTimeField(auto_now_add=True)
    hits = models.PositiveIntegerField(default=0)
    is_private = models.BooleanField(default=False)

    def __str__(self):
        return self.title

class BaseQuestion(models.Model):
    """Abstract base model for all questions."""
    QUESTION_TYPES = [
        ('MCQ', 'Multiple Choice'),
        ('WRITTEN', 'Written Answer'),
        ('DRAG_DROP', 'Drag and Drop'),
    ]
    # Use UUID as primary key to ensure uniqueness across all question types
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    is_latex = models.BooleanField(default=False)
    quiz = models.ForeignKey("Quiz", on_delete=models.CASCADE, related_name="%(class)s_questions")
    text = models.TextField()
    question_type = models.CharField(max_length=200, choices=QUESTION_TYPES)

    class Meta:
        abstract = True

    def __str__(self):
        return self.text


class MultipleChoiceQuestion(BaseQuestion):
    """Model for multiple-choice questions with four options."""
    option_1 = models.CharField(max_length=200)
    option_2 = models.CharField(max_length=200)
    option_3 = models.CharField(max_length=200)
    option_4 = models.CharField(max_length=200)
    is_latex_option_1 = models.BooleanField(default=False)
    is_latex_option_2 = models.BooleanField(default=False)
    is_latex_option_3 = models.BooleanField(default=False)
    is_latex_option_4 = models.BooleanField(default=False)
    is_correct_option_1 = models.BooleanField(default=False)
    is_correct_option_2 = models.BooleanField(default=False)
    is_correct_option_3 = models.BooleanField(default=False)
    is_correct_option_4 = models.BooleanField(default=False)

    def clean(self):
        """Ensure at least one option is correct."""
        if not any([self.is_correct_option_1, self.is_correct_option_2, 
                    self.is_correct_option_3, self.is_correct_option_4]):
            raise ValidationError("At least one option must be marked as correct.")
    


class DragDropQuestion(BaseQuestion):
    """Model for Drag and Drop questions."""
    correct_answer = models.TextField(blank=True, null=True)
    draggable_words = models.JSONField(blank=True, null=True)

    def clean(self):
        """Ensure there is at least one correct answer."""
        if not self.correct_answer:
            raise ValidationError("A correct answer is required for Drag and Drop questions.")


class WrittenQuestion(BaseQuestion):
    """Model for open-ended written questions."""
    answer = models.TextField(blank=True, null=True)
