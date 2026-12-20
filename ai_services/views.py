from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import student_required
from .forms import StudentDoubtFeedbackForm, StudentDoubtForm
from .models import StudentDoubt
from .services import AIServiceError, answer_student_doubt


@student_required
def doubt_clearance(request):
    initial = {}
    requested_course_id = request.GET.get('course')
    if requested_course_id and request.user.enrollments.filter(course_id=requested_course_id,is_active=True,).exists():
        initial['course'] = requested_course_id

    form = StudentDoubtForm(request.POST or None,student=request.user,initial=initial if request.method == 'GET' else None,)
    if request.method == 'POST' and form.is_valid():
        course = form.cleaned_data['course']
        question = form.cleaned_data['question'].strip()
        recent_doubts = StudentDoubt.objects.filter(student=request.user,course=course,).order_by('-created_at')[:5]
        history = [
            {'question': doubt.question, 'answer': doubt.answer}
            for doubt in reversed(list(recent_doubts))
        ]
        try:
            answer = answer_student_doubt(question, course=course, history=history)
        except AIServiceError as exc:
            messages.error(request, str(exc))
        else:
            StudentDoubt.objects.create(
                student=request.user,
                course=course,
                question=question,
                answer=answer,
            )
            messages.success(request, 'Your answer is ready. Let us know if it helped.')
            return redirect('student_doubt_clearance')

    doubts = StudentDoubt.objects.filter(
        student=request.user,
    ).select_related('course')[:15]
    return render(request, 'student/doubt_clearance.html', {
        'form': form,
        'doubts': doubts,
    })


@student_required
@require_POST
def doubt_feedback(request, doubt_id):
    doubt = get_object_or_404(StudentDoubt, pk=doubt_id, student=request.user)
    form = StudentDoubtFeedbackForm(request.POST)
    if form.is_valid():
        doubt.feedback = form.cleaned_data['feedback']
        doubt.feedback_comment = form.cleaned_data['comment'].strip()
        doubt.feedback_updated_at = timezone.now()
        doubt.save(update_fields=['feedback', 'feedback_comment', 'feedback_updated_at'])
        messages.success(request, 'Thanks for your feedback.')
    else:
        messages.error(request, 'Please choose whether this answer was helpful.')
    return redirect('student_doubt_clearance')
