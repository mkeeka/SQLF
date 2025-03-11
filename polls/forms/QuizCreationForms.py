from django import forms
from polls.models import Quiz, MultipleChoiceQuestion, DragDropQuestion, WrittenQuestion


class QuizForm(forms.ModelForm):
    class Meta:
        model = Quiz
        fields = ['title', 'subject', 'description']
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if self.instance and not self.instance.pk and user and user.role == 'teacher':
            self.instance.created_by = user


class QuestionTypeForm(forms.Form):
    """Form to select question type before creating the actual question."""
    question_type = forms.ChoiceField(
        choices=MultipleChoiceQuestion.QUESTION_TYPES,
        label="Question Type",
        widget=forms.RadioSelect
    )


class MultipleChoiceQuestionForm(forms.ModelForm):
    class Meta:
        model = MultipleChoiceQuestion
        fields = [
            'text','is_latex', 'option_1', 'is_latex_option_1', 'option_2', 'is_latex_option_2', 'option_3', 'is_latex_option_3', 'option_4','is_latex_option_4', 
            'is_correct_option_1', 'is_correct_option_2', 'is_correct_option_3', 'is_correct_option_4'
        ]
        labels = {
            'text': 'Question Text',
            'option_1': 'Option 1',
            'is_latex_option_1': 'Is Option 1 LaTeX',
            'option_2': 'Option 2',
            'is_latex_option_2': 'Is Option 2 LaTeX',
            'option_3': 'Option 3',
            'is_latex_option_3': 'Is Option 3 LaTeX',
            'option_4': 'Option 4',
            'is_latex_option_4': 'Is Option 4 LaTeX',
            'is_correct_option_1': 'Is Option 1 Correct?',
            'is_correct_option_2': 'Is Option 2 Correct?',
            'is_correct_option_3': 'Is Option 3 Correct?',
            'is_correct_option_4': 'Is Option 4 Correct?',
            'is_latex': 'Is Question LaTeX'
        }
    
    def __init__(self, *args, **kwargs):
        quiz = kwargs.pop('quiz', None)
        super().__init__(*args, **kwargs)
        if quiz:
            self.instance.quiz = quiz
            self.instance.question_type = 'MCQ'


class DragDropQuestionForm(forms.ModelForm):
    draggable_words_field = forms.CharField(
        widget=forms.Textarea(attrs={'placeholder': 'Enter draggable words, one per line (if LaTeX, formatting should be like: "$$ Answer $$").'}),
        label="Draggable Words",
        help_text="Enter one word per line. These will be the options users can drag.",
    )
    
    correct_answer_field = forms.CharField(
        widget=forms.Textarea(attrs={'placeholder': 'Enter the correct draggable words in the order they should appear in the sentence (if LaTeX, formatting should be like: "$$ Answer $$").'}),
        label="Correct Answer",
        help_text="Enter the answer as the correct ordering of draggable words."
    )
    
    class Meta:
        model = DragDropQuestion
        fields = ['text', 'is_latex']
        labels = {
            'text': 'Question Text', 'is_latex': 'Is Question LaTeX'
        }
    
    def __init__(self, *args, **kwargs):
        quiz = kwargs.pop('quiz', None)
        super().__init__(*args, **kwargs)
        if quiz:
            self.instance.quiz = quiz
            self.instance.question_type = 'DRAG_DROP'
        
        if self.instance.pk:
            self.fields['draggable_words_field'].initial = '\n'.join(self.instance.draggable_words or [])
            self.fields['correct_answer_field'].initial = self.instance.correct_answer or ''

    def clean(self):
        cleaned_data = super().clean()
        
        draggable_words = cleaned_data.get('draggable_words_field', '').strip().split('\n')
        correct_answer = cleaned_data.get('correct_answer_field', '').strip()
        
        draggable_words = [word.strip() for word in draggable_words if word.strip()]

        if not draggable_words:
            raise forms.ValidationError("You must provide at least one draggable word.")
        
        if not correct_answer:
            raise forms.ValidationError("You must provide a correct answer.")

        self.instance.draggable_words = draggable_words
        self.instance.correct_answer = correct_answer
        
        return cleaned_data


class WrittenQuestionForm(forms.ModelForm):
    class Meta:
        model = WrittenQuestion
        fields = ['text', 'is_latex']
        labels = {
            'text': 'Question Text',
            'is_latex': 'Is Question LaTeX'
        }
    
    def __init__(self, *args, **kwargs):
        quiz = kwargs.pop('quiz', None)
        super().__init__(*args, **kwargs)
        if quiz:
            self.instance.quiz = quiz
            self.instance.question_type = 'WRITTEN'
