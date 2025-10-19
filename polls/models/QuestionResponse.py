from django.db import models 
from polls.models import User, MultipleChoiceQuestion, WrittenQuestion, DragDropQuestion


class QuestionResponse(models.Model):
    user = models.TextField(default="")
    response = models.TextField(default="")  
    is_correct = models.BooleanField(default=False)
    host = models.ForeignKey(User, on_delete=models.CASCADE, related_name="%(class)s_hosted_responses")
    quiz = models.ForeignKey('Quiz', on_delete=models.CASCADE, related_name="%(class)s_responses")

    def update_correctness(self):
        raise NotImplementedError("Subclasses must implement update_correctness()")


class QuestionMCQResponse(QuestionResponse):
    question = models.ForeignKey(MultipleChoiceQuestion, on_delete=models.CASCADE, related_name="mcq_responses")
    def update_correctness(self):
        correct_answers = [
            i + 1 for i, is_correct in enumerate([
                self.question.is_correct_option_1,
                self.question.is_correct_option_2,
                self.question.is_correct_option_3,
                self.question.is_correct_option_4
            ]) if is_correct
        ]
        self.is_correct = int(self.response) in correct_answers
        self.save()


class QuestionWrittenResponse(QuestionResponse):
    question = models.ForeignKey(WrittenQuestion, on_delete=models.CASCADE, related_name="written_responses")
    def update_correctness(self):
        self.is_correct = False
        self.save()


class QuestionDragDropResponse(QuestionResponse):
    question = models.ForeignKey(DragDropQuestion, on_delete=models.CASCADE, related_name="dragdrop_responses")
    def update_correctness(self):
        correct_answer_list = self.question.correct_answer.lower().split()
        student_answer_list = eval(self.response) if isinstance(self.response, str) else self.response
        self.is_correct = correct_answer_list == student_answer_list
        self.save()
