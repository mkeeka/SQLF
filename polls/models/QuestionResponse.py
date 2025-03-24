from django.db import models 
from polls.models import User, MultipleChoiceQuestion, WrittenQuestion, DragDropQuestion
from polls.models import BaseQuestion



class QuestionResponse(models.Model):
    user = models.TextField(default="")
    response = models.TextField(default="")  
    is_correct = models.BooleanField(default=False)
    host = models.ForeignKey(User, on_delete=models.CASCADE, related_name="%(class)s_hosted_responses")
    quiz = models.ForeignKey('Quiz', on_delete=models.CASCADE, related_name="%(class)s_responses")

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

        elif isinstance(self.question, DragDropQuestion):
            correct_answer = self.question.correct_answer  
            student_answer = self.response  
            
            correct_answer_list = correct_answer.lower().split()  
            student_answer_list = eval(student_answer) if isinstance(student_answer, str) else student_answer
            
            # Compare both lists
            self.is_correct = correct_answer_list == student_answer_list

        self.save()

class QuestionMCQResponse(QuestionResponse):
    question = models.ForeignKey(MultipleChoiceQuestion, on_delete=models.CASCADE, related_name="mcq_responses")

class QuestionWrittenResponse(QuestionResponse):
    question = models.ForeignKey(WrittenQuestion, on_delete=models.CASCADE, related_name="written_responses")

class QuestionDragDropResponse(QuestionResponse):
    question = models.ForeignKey(DragDropQuestion, on_delete=models.CASCADE, related_name="dragdrop_responses")
