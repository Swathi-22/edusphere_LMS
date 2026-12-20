from django.conf import settings
from django.db import models

from courses.models import Course


class StudentDoubt(models.Model):
    class Feedback(models.TextChoices):
        HELPFUL = 'HELPFUL', 'Helpful'
        NEEDS_IMPROVEMENT = 'NEEDS_IMPROVEMENT', 'Needs improvement'

    student = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='student_doubts',)
    course = models.ForeignKey(Course,on_delete=models.SET_NULL,null=True,blank=True,related_name='student_doubts',)
    question = models.TextField()
    answer = models.TextField()
    feedback = models.CharField(max_length=20, choices=Feedback.choices, blank=True)
    feedback_comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    feedback_updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return f'{self.student} - {self.question[:60]}'
