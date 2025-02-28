from django.db import models
from django.forms import ValidationError
from polls.models import User

class Quiz(models.Model):
    """Model for a quiz."""
    
    title = models.CharField(max_length=200, unique=True)
    description = models.TextField(blank=True, null=True)
    created_by = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        limit_choices_to={'role': 'teacher'}
    )
    created_at = models.DateTimeField(auto_now_add=True)
    hits = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.title


class Question(models.Model):
    """Model for questions in a quiz."""
    
    QUESTION_TYPES = [
        ('MCQ', 'Multiple Choice'),
        ('WRITTEN', 'Written Answer'),
        ('DRAG_DROP', 'Drag and Drop'),
    ]

    quiz = models.ForeignKey("Quiz", on_delete=models.CASCADE, related_name="questions")
    text = models.TextField()
    question_type = models.CharField(max_length=200, choices=QUESTION_TYPES, default='MCQ')

    # Multiple Choice Question fields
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

    # Drag and Drop Question fields
    correct_answer = models.TextField(blank=True, null=True)
    draggable_words = models.JSONField(blank=True, null=True)
    is_latex = models.BooleanField(default=False)


    def clean(self):
        """Ensure at least one option is marked as correct."""
        if self.question_type == 'MCQ' and not any([self.is_correct_option_1, self.is_correct_option_2, self.is_correct_option_3, self.is_correct_option_4]):
            raise ValidationError("At least one option must be marked as correct.")

    def save(self, *args, **kwargs):
        """Override save method to validate before saving."""
        self.clean() 
        super().save(*args, **kwargs)

    def __str__(self):
        return self.text

