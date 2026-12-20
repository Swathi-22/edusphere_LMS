
from django import forms
from .models import Assignment, AssignmentSubmission, Quiz,Question, Choice



class AssignmentForm(forms.ModelForm):
    class Meta:
        model = Assignment
        fields = ["lesson","title","instructions","attachment","due_date","max_marks","is_published",]

        widgets = {"lesson": forms.Select(attrs={"class": "form-select",}),
            "title": forms.TextInput(attrs={"class": "form-control","placeholder": "Enter assignment title",}),
            "instructions": forms.Textarea(attrs={"class": "form-control","rows": 5,"placeholder": "Enter assignment instructions",}),
            "attachment": forms.ClearableFileInput(attrs={"class": "form-control",}),
            "due_date": forms.DateTimeInput(attrs={"class": "form-control","type": "datetime-local",}),
            "max_marks": forms.NumberInput(attrs={"class": "form-control","min": 1,}),
            "is_published": forms.CheckboxInput(attrs={"class": "form-check-input",}),}


class AssignmentSubmissionForm(forms.ModelForm):
    class Meta:
        model = AssignmentSubmission
        fields = ["submitted_file"]



class QuizForm(forms.ModelForm):
    class Meta:
        model = Quiz
        fields = ["lesson","title","description","duration_minutes","passing_marks","max_attempts","show_correct_answers","is_published",]
        widgets = {"lesson": forms.Select(attrs={"class": "form-select",}),
            "title": forms.TextInput(attrs={"class": "form-control","placeholder": "Enter quiz title",}),
            "description": forms.Textarea(attrs={"class": "form-control","rows": 4,"placeholder": "Enter quiz description",}),
            "duration_minutes": forms.NumberInput(attrs={"class": "form-control","min": 1,}),
            "passing_marks": forms.NumberInput(attrs={"class": "form-control","min": 0,}),
            "max_attempts": forms.NumberInput(attrs={"class": "form-control","min": 1,}),
            "show_correct_answers": forms.CheckboxInput(attrs={"class": "form-check-input",}),
            "is_published": forms.CheckboxInput(attrs={"class": "form-check-input",}),}


class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ["question_text", "marks", "order"]


class ChoiceForm(forms.ModelForm):
    class Meta:
        model = Choice
        fields = ["choice_text", "is_correct"]
