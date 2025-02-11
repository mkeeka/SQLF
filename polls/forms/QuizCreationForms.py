from django import forms
from polls.models import Quiz, Question

class QuizForm(forms.ModelForm):
    class Meta:
        model = Quiz
        fields = ['title', 'description']

class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ['quiz', 'text', 'option_1', 'option_2', 'option_3', 'option_4', 'correct_option']
        widgets = {
            'quiz': forms.HiddenInput(),
        }
