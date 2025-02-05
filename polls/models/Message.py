from django.db import models

class Messages(models.Model):
    host_name = models.CharField(max_length=255)
    text = models.TextField()
    isLatex = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

class MessageResponse(models.Model):
    question = models.ForeignKey(Messages, related_name='responses', on_delete=models.CASCADE)
    text = models.TextField()
    isLatex = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
