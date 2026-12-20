
from django.urls import path
from . import views

app_name = "assessments"


urlpatterns = [
    path("instructor/",views.instructor_assessments,name="instructor_dashboard"),
    path("instructor/assignments/create/",views.create_assignment,name="create_assignment"),
    path("instructor/assignments/<int:pk>/view/",views.assignment_view,name="assignment_view"),
    path("instructor/assignments/<int:pk>/edit/",views.assignment_edit,name="assignment_edit"),
    path("instructor/assignments/<int:assignment_id>/submissions/",views.assignment_submissions,name="assignment_submissions"),
    path("instructor/submissions/<int:submission_id>/grade/",views.grade_submission,name="grade_submission"),
    path("instructor/quizzes/create/",views.create_quiz,name="create_quiz"),
    path("instructor/quizzes/<int:pk>/view/",views.quiz_view,name="quiz_view"),
    path("instructor/quizzes/<int:pk>/edit/",views.quiz_edit,name="quiz_edit"),
    path("instructor/quizzes/<int:quiz_id>/questions/add/",views.add_question,name="add_question"),
    path("instructor/questions/<int:pk>/edit/",views.question_edit,name="question_edit"),

    path("assignments/",views.student_assignments,name="student_assignments"),
    path("assignments/<int:assignment_id>/submit/",views.submit_assignment,name="submit_assignment"),
    path("quizzes/",views.student_quizzes,name="student_quizzes"),
    path("quizzes/<int:quiz_id>/start/",views.start_quiz,name="start_quiz"),
    path("quizzes/attempt/<int:attempt_id>/",views.take_quiz,name="take_quiz"),
    path("quizzes/result/<int:attempt_id>/",views.quiz_result,name="quiz_result"),

]
