from django import forms

from courses.models import Course

from .models import StudentDoubt


class StudentDoubtForm(forms.Form):
    course = forms.ModelChoiceField(
        queryset=Course.objects.none(),
        required=False,
        label='Course context',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    question = forms.CharField(
        max_length=4000,
        label='What would you like help with?',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Share your question. Include what you have tried so far...',
        }),
    )

    def __init__(self, *args, student, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['course'].queryset = Course.objects.filter(
            enrollments__student=student,
            enrollments__is_active=True,
        ).distinct().order_by('title')
        self.fields['course'].empty_label = 'General question'


class StudentDoubtFeedbackForm(forms.Form):
    feedback = forms.ChoiceField(choices=StudentDoubt.Feedback.choices)
    comment = forms.CharField(
        max_length=1000,
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control form-control-sm',
            'rows': 2,
            'placeholder': 'Optional: tell us what would make this answer better.',
        }),
    )
