from datetime import timedelta
from django.contrib import messages
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST
from accounts.decorators import instructor_required, student_required
from courses.models import Course, Lesson
from enrollments.models import Enrollment
from django.contrib.auth.decorators import login_required
from .models import Assignment,AssignmentSubmission,Quiz, Question,Choice,QuizAttempt, QuizAnswer
from .forms import AssignmentForm,AssignmentSubmissionForm,QuizForm,QuestionForm


def enrolled_course_ids(user):
    return Enrollment.objects.filter(student=user,is_active=True).values_list("course_id", flat=True)


@instructor_required
def instructor_assessments(request):
    assignments = Assignment.objects.filter(course__instructor=request.user).select_related("course","lesson").order_by("-created_at")
    quizzes = Quiz.objects.filter(course__instructor=request.user).select_related("course","lesson").prefetch_related("questions").order_by("-created_at")
    return render(request,"assessments/instructor_dashboard.html",{"assignments": assignments,"quizzes": quizzes,})


@instructor_required
def create_assignment(request):
    courses = Course.objects.filter(instructor=request.user)
    form = AssignmentForm(request.POST or None,request.FILES or None)
    form.fields["lesson"].queryset = Lesson.objects.filter(section__course__in=courses)

    if request.method == "POST" and form.is_valid():
        course_id = request.POST.get("course")
        course = courses.filter(pk=course_id).first()
        if not course:
            form.add_error(None,"Please select a valid course.")
        else:
            assignment = form.save(commit=False)
            assignment.course = course
            if (assignment.lesson and assignment.lesson.section.course_id != course.id):
                form.add_error("lesson","Select a lesson from the selected course.")
            else:
                assignment.save()
                messages.success(request,"Assignment created successfully.")
                return redirect("assessments:instructor_dashboard")
    return render(request,"assessments/assignment_form.html",{"form": form,"courses": courses,"is_edit": False,})


@instructor_required
def assignment_view(request, pk):
    assignment = get_object_or_404(Assignment.objects.select_related("course","lesson"),pk=pk,course__instructor=request.user)
    submissions = assignment.submissions.select_related("student").order_by("-submitted_at")
    return render(request,"assessments/instructor_assignment_detail.html",{"assignment": assignment,"submissions": submissions,})


@instructor_required
def assignment_edit(request, pk):
    courses = Course.objects.filter(instructor=request.user)
    assignment = get_object_or_404( Assignment,pk=pk,course__instructor=request.user)
    form = AssignmentForm(request.POST or None,request.FILES or None,instance=assignment)
    form.fields["lesson"].queryset = Lesson.objects.filter(section__course__in=courses)

    if request.method == "POST" and form.is_valid():
        course_id = request.POST.get("course",assignment.course_id)
        course = courses.filter(pk=course_id).first()
        if not course:
            form.add_error(None,"Please select a valid course.")
        else:
            updated_assignment = form.save(commit=False)
            updated_assignment.course = course
            if (updated_assignment.lesson and updated_assignment.lesson.section.course_id != course.id):
                form.add_error("lesson","Select a lesson from the selected course.")
            else:
                updated_assignment.save()
                messages.success(request,"Assignment updated successfully.")
                return redirect("assessments:instructor_dashboard")
    return render(request,"assessments/assignment_form.html",{"form": form,"courses": courses,"assignment": assignment,"is_edit": True,})


@instructor_required
def create_quiz(request):
    courses = Course.objects.filter(instructor=request.user)
    form = QuizForm(request.POST or None)
    form.fields["lesson"].queryset = Lesson.objects.filter(section__course__in=courses)

    if request.method == "POST" and form.is_valid():
        course_id = request.POST.get("course")
        course = courses.filter(pk=course_id).first()
        if not course:
            form.add_error( None, "Please select a valid course." )
        else:
            quiz = form.save(commit=False)
            quiz.course = course
            if (quiz.lesson and quiz.lesson.section.course_id != course.id):
                form.add_error("lesson","Select a lesson from the selected course.")
            else:
                quiz.save()
                messages.success(request,"Quiz created successfully. Now add questions.")
                return redirect("assessments:add_question",quiz_id=quiz.id)
    return render(request,"assessments/quiz_form.html",{"form": form, "courses": courses, "is_edit": False,})


@instructor_required
def quiz_view(request, pk):
    quiz = get_object_or_404(Quiz.objects.select_related( "course", "lesson").prefetch_related("questions__choices"),pk=pk,course__instructor=request.user)
    return render( request,"assessments/instructor_quiz_detail.html",{"quiz": quiz,})


@instructor_required
def quiz_edit(request, pk):
    courses = Course.objects.filter(instructor=request.user)
    quiz = get_object_or_404(Quiz,pk=pk,course__instructor=request.user)
    form = QuizForm(request.POST or None,instance=quiz)
    form.fields["lesson"].queryset = Lesson.objects.filter( section__course__in=courses)

    if request.method == "POST" and form.is_valid():
        course_id = request.POST.get( "course",quiz.course_id)
        course = courses.filter(pk=course_id).first()

        if not course:
            form.add_error( None,"Please select a valid course.")
        else:
            updated_quiz = form.save(commit=False)
            updated_quiz.course = course
            if (updated_quiz.lesson and updated_quiz.lesson.section.course_id != course.id):
                form.add_error("lesson","Select a lesson from the selected course.")
            else:
                updated_quiz.save()
                messages.success(request,"Quiz updated successfully.")
                return redirect("assessments:instructor_dashboard")
    return render(request,"assessments/quiz_form.html",{"form": form,"courses": courses,"quiz": quiz,"is_edit": True,})


@instructor_required
def add_question(request, quiz_id):
    quiz = get_object_or_404( Quiz,pk=quiz_id,course__instructor=request.user)
    form = QuestionForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        choice_texts = [request.POST.get(f"choice_{i}","").strip() for i in range(1, 5)]
        correct = request.POST.get("correct_choice")
        if not all(choice_texts):
            messages.error(request,"Enter all four answer choices.")
        elif correct not in ("1", "2", "3", "4"):
            messages.error(request,"Select the correct answer.")
        else:
            with transaction.atomic():
                question = form.save(commit=False)
                question.quiz = quiz
                question.save()
                for index, choice_text in enumerate(choice_texts,start=1):
                    Choice.objects.create(question=question,choice_text=choice_text,is_correct=(str(index) == correct))
            messages.success(request,"Question added successfully.")
            if "add_another" in request.POST:
                return redirect( "assessments:add_question", quiz_id=quiz.id)
            return redirect("assessments:quiz_view",pk=quiz.id)
    return render(request,"assessments/question_form.html",{ "form": form, "quiz": quiz, "heading": "Add Question", })


@instructor_required
def question_edit(request, pk):
    question = get_object_or_404( Question.objects.select_related("quiz"),pk=pk,quiz__course__instructor=request.user)
    existing_choices = list(question.choices.all().order_by("id"))
    correct_choice = ""
    for index, choice in enumerate(existing_choices,start=1):
        if choice.is_correct:
            correct_choice = str(index)
            break
    form = QuestionForm(request.POST or None,instance=question)
    if request.method == "POST" and form.is_valid():
        choice_texts = [request.POST.get(f"choice_{i}","").strip() for i in range(1, 5)]
        correct = request.POST.get("correct_choice")
        if not all(choice_texts):
            messages.error(request,"Enter all four answer choices.")
        elif correct not in ("1", "2", "3", "4"):
            messages.error(request,"Select the correct answer.")
        else:
            with transaction.atomic():
                updated_question = form.save()
                updated_question.choices.all().delete()
                for index, choice_text in enumerate(choice_texts,start=1):
                    Choice.objects.create(question=updated_question,choice_text=choice_text,is_correct=(str(index) == correct))
            messages.success(request,"Question updated successfully.")
            return redirect("assessments:quiz_view",pk=question.quiz_id)
    return render(request,"assessments/question_form.html",{"form": form,"quiz": question.quiz,"question": question,"choices": existing_choices,"correct_choice": correct_choice,"heading": "Edit Question",})


@instructor_required
def assignment_submissions(request, assignment_id):
    assignment = get_object_or_404( Assignment,pk=assignment_id,course__instructor=request.user)
    submissions = assignment.submissions.select_related("student").order_by("-submitted_at")
    return render(request,"assessments/submissions.html",{"assignment": assignment,"submissions": submissions,})


@instructor_required
@require_POST
def grade_submission(request, submission_id):
    submission = get_object_or_404(AssignmentSubmission,pk=submission_id,assignment__course__instructor=request.user)
    try:
        marks = int( request.POST.get("marks", ""))
    except (TypeError, ValueError):
        messages.error(request,"Enter valid marks.")
        return redirect( "assessments:assignment_submissions",assignment_id=submission.assignment_id )
    
    if marks < 0 or marks > submission.assignment.max_marks:
        messages.error(request,"Marks are outside the allowed range.")
    else:
        submission.marks_obtained = marks
        submission.feedback = request.POST.get( "feedback","").strip()
        submission.status = AssignmentSubmission.Status.GRADED
        submission.save(update_fields=["marks_obtained","feedback","status",])
        messages.success(request,"Submission graded successfully.")
    return redirect("assessments:assignment_submissions",assignment_id=submission.assignment_id)


@student_required
def student_assignments(request):
    assignments = list(Assignment.objects.filter(course_id__in=enrolled_course_ids(request.user),is_published=True).select_related("course","lesson").order_by("due_date"))

    for assignment in assignments:
        assignment.student_submission = (AssignmentSubmission.objects.filter(assignment=assignment,student=request.user).first())
    return render(request,"assessments/student_assignments.html",{"assignments": assignments,"now": timezone.now(),})


@student_required
def submit_assignment(request, assignment_id):
    assignment = get_object_or_404(Assignment,pk=assignment_id, course_id__in=enrolled_course_ids(request.user),is_published=True)

    if timezone.now() > assignment.due_date:
        messages.error(request,"The assignment deadline has passed.")
        return redirect("assessments:student_assignments")
    existing = AssignmentSubmission.objects.filter(assignment=assignment,student=request.user).first()
    form = AssignmentSubmissionForm(request.POST or None,request.FILES or None,instance=existing)

    if request.method == "POST" and form.is_valid():
        submission = form.save(commit=False)
        submission.assignment = assignment
        submission.student = request.user
        submission.status = AssignmentSubmission.Status.SUBMITTED
        submission.marks_obtained = None
        submission.feedback = ""
        submission.save()
        messages.success(request,"Assignment submitted successfully.")
        return redirect("assessments:student_assignments")
    return render(request,"assessments/submit_assignment.html",{"assignment": assignment,"form": form,"existing": existing,})


@login_required
@student_required
def student_quizzes(request):
    course_ids = enrolled_course_ids(request.user)
    quizzes = Quiz.objects.filter(course_id__in=course_ids,is_published=True).select_related("course").order_by("-created_at")

    for quiz in quizzes:
        quiz.attempts = QuizAttempt.objects.filter(quiz=quiz,student=request.user).order_by("-started_at")
    return render(request,"assessments/student_quizzes.html",{"quizzes": quizzes,})


@student_required
def start_quiz(request, quiz_id):
    quiz = get_object_or_404(Quiz,pk=quiz_id,course_id__in=enrolled_course_ids(request.user),is_published=True)
    if not quiz.questions.exists():
        messages.error(request,"This quiz has no questions yet.")
        return redirect("assessments:student_quizzes")
    attempts = QuizAttempt.objects.filter(quiz=quiz,student=request.user)
    active_attempt = attempts.filter(status=QuizAttempt.Status.IN_PROGRESS).first()
    if active_attempt:
        return redirect("assessments:take_quiz",attempt_id=active_attempt.id)
    submitted_attempts = attempts.filter(status=QuizAttempt.Status.SUBMITTED).count()
    if submitted_attempts >= quiz.max_attempts:
        messages.error(request,"You have used all your attempts.")
        return redirect("assessments:student_quizzes")
    attempt = QuizAttempt.objects.create(quiz=quiz,student=request.user)
    return redirect("assessments:take_quiz",attempt_id=attempt.id)


@student_required
def take_quiz(request, attempt_id):
    attempt = get_object_or_404(QuizAttempt.objects.select_related("quiz"),pk=attempt_id,student=request.user,status=QuizAttempt.Status.IN_PROGRESS,quiz__course_id__in=enrolled_course_ids(request.user))
    quiz = attempt.quiz
    deadline = attempt.started_at + timedelta(minutes=quiz.duration_minutes)
    questions = quiz.questions.prefetch_related("choices")

    if timezone.now() >= deadline:
        return finish_quiz(attempt,request,questions)
    if request.method == "POST":
        score = 0
        with transaction.atomic():
            for question in questions:
                selected_id = request.POST.get(f"question_{question.id}")
                selected = None
                if selected_id:
                    selected = question.choices.filter(pk=selected_id).first()
                awarded = (question.marks if selected and selected.is_correct else 0)
                score += awarded
                QuizAnswer.objects.update_or_create(attempt=attempt,question=question,defaults={"selected_choice": selected,"marks_awarded": awarded,})
            attempt.score = score
            attempt.status = QuizAttempt.Status.SUBMITTED
            attempt.submitted_at = timezone.now()
            attempt.save(update_fields=["score","status","submitted_at",])
        return redirect("assessments:quiz_result",attempt_id=attempt.id)
    return render(request,"assessments/take_quiz.html",{"attempt": attempt, "quiz": quiz,"questions": questions,"deadline": deadline,})


def finish_quiz(attempt, request, questions):
    score = sum(answer.marks_awarded for answer in attempt.answers.all())
    attempt.score = score
    attempt.status = QuizAttempt.Status.SUBMITTED
    attempt.submitted_at = timezone.now()
    attempt.save(update_fields=["score", "status","submitted_at",])
    messages.info(request,"Time is over. Your quiz was submitted.")
    return redirect("assessments:quiz_result", attempt_id=attempt.id)


@login_required
@student_required
def quiz_result(request, attempt_id):
    attempt = get_object_or_404(QuizAttempt.objects.select_related("quiz", "quiz__course"), pk=attempt_id,student=request.user,status=QuizAttempt.Status.SUBMITTED,)
    quiz = attempt.quiz
    answers = QuizAnswer.objects.filter(attempt=attempt).select_related("question","selected_choice",).prefetch_related("question__choices").order_by("question__order")
    total_marks = sum(question.marks for question in quiz.questions.all())
    passed = attempt.score >= quiz.passing_marks
    score_percentage = (attempt.score / total_marks * 100) if total_marks > 0 else 0
    return render(request,"assessments/quiz_result.html",{"attempt": attempt,"quiz": quiz,"answers": answers,"total_marks": total_marks,"passed": passed,"score_percentage": score_percentage,})