from django import forms
from polls.models import Quiz, Question


class QuizForm(forms.ModelForm):
    class Meta:
        model = Quiz
        fields = ['title', 'description']

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if self.instance and not self.instance.pk and user and user.role == 'teacher':
            self.instance.created_by = user


class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = [
            'text', 'option_1', 'option_2', 'option_3', 'option_4',
            'is_correct_option_1', 'is_correct_option_2', 'is_correct_option_3', 'is_correct_option_4', 'is_latex'
        ]
        labels = {
            'text': 'Question Text',
            'option_1': 'Option 1',
            'option_2': 'Option 2',
            'option_3': 'Option 3',
            'option_4': 'Option 4',
            'is_correct_option_1': 'Option 1',
            'is_correct_option_2': 'Option 2',
            'is_correct_option_3': 'Option 3',
            'is_correct_option_4': 'Option 4',
            'is_latex': 'Is LaTeX'
        }

    def __init__(self, *args, **kwargs):
        quiz = kwargs.pop('quiz', None)
        super().__init__(*args, **kwargs)
        if quiz:
            self.instance.quiz = quiz