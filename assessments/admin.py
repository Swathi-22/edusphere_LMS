
from django.contrib import admin
from .models import Assignment, AssignmentSubmission, Quiz, Question, Choice, QuizAttempt, QuizAnswer


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "due_date", "max_marks", "is_published")
    list_filter = ("is_published", "course")
    search_fields = ("title", "course__title")


@admin.register(AssignmentSubmission)
class AssignmentSubmissionAdmin(admin.ModelAdmin):
    list_display = ("assignment", "student", "status", "marks_obtained")
    list_filter = ("status",)


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 4


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    inlines = [ChoiceInline]


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "duration_minutes", "is_published")


admin.site.register(QuizAttempt)
admin.site.register(QuizAnswer)
admin.site.register(Choice)
