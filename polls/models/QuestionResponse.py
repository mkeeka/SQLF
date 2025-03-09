from django.db import models 
from polls.models import User, MultipleChoiceQuestion



class QuestionResponse(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    question = models.ForeignKey(MultipleChoiceQuestion, on_delete=models.CASCADE)
    response = models.TextField(default="")  
    is_correct = models.BooleanField(default=False)
    host = models.ForeignKey(User, on_delete=models.CASCADE, related_name="hosted_responses")

    class Meta:
        unique_together = ('user', 'question', 'host') 

    def update_correctness(self):
        if isinstance(self.question, MultipleChoiceQuestion):
            correct_answers = [
                i+1 for i, is_correct in enumerate([
                    self.question.is_correct_option_1, 
                    self.question.is_correct_option_2, 
                    self.question.is_correct_option_3, 
                    self.question.is_correct_option_4
                ]) if is_correct
            ]
            self.is_correct = int(self.response) in correct_answers
        self.save()