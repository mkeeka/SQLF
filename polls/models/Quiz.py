from django.db import models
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

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions")
    text = models.TextField()
    question_type = models.CharField(max_length=200, choices=QUESTION_TYPES, default='MCQ')

    # Multiple Choice Question fields
    option_1 = models.CharField(max_length=200, blank=True, null=True)
    option_2 = models.CharField(max_length=200, blank=True, null=True)
    option_3 = models.CharField(max_length=200, blank=True, null=True)
    option_4 = models.CharField(max_length=200, blank=True, null=True)
    correct_option = models.PositiveSmallIntegerField(choices=[
        (1, 'Option 1'),
        (2, 'Option 2'),
        (3, 'Option 3'),
        (4, 'Option 4')
    ], blank=True, null=True)

    def __str__(self):
        return self.text
    
    # Drag and Drop Question fields
    correct_answer = models.TextField(blank=True, null=True)
    draggable_words = models.JSONField(blank=True, null=True)

    

