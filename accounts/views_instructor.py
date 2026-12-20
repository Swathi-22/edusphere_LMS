import httpx
import ollama
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.db.models import Count
from courses.models import Course, CourseSection, Lesson
from courses.forms import CourseForm, SectionForm, LessonForm
from enrollments.models import Enrollment
from .decorators import instructor_required


@instructor_required
def instructor_dashboard(request):
    qs=Course.objects.filter(instructor=request.user)
    context={'total_courses':qs.count(),'published_courses':qs.filter(status='PUBLISHED').count(),'pending_courses':qs.filter(status='PENDING').count(),'draft_courses':qs.filter(status='DRAFT').count(),'rejected_courses':qs.filter(status='REJECTED').count(),'total_students':Enrollment.objects.filter(course__instructor=request.user,is_active=True).values('student').distinct().count(),'recent_courses':qs.select_related('category').order_by('-created_at')[:6]}
    return render(request,'instructor/dashboard.html',context)


@instructor_required
def instructor_courses(request):
    courses=Course.objects.filter(instructor=request.user).select_related('category').order_by('-created_at')
    return render(request,'instructor/courses.html',{'courses':courses})


@instructor_required
def course_create(request):
    form=CourseForm(request.POST or None,request.FILES or None)
    if request.method=='POST' and form.is_valid():
        course=form.save(commit=False); course.instructor=request.user; course.status=Course.Status.DRAFT; course.save()
        messages.success(request,'Course created. Add sections and lessons next.')
        return redirect('instructor_course_content',course_id=course.id)
    return render(request,'instructor/course_form.html',{'form':form,'heading':'Create course'})


@instructor_required
def course_edit(request,course_id):
    course=get_object_or_404(Course,pk=course_id,instructor=request.user)
    if course.status=='PUBLISHED':
        messages.warning(request,'Published course editing is disabled in this initial workflow. Contact Admin to reopen it.')
        return redirect('instructor_courses')
    form=CourseForm(request.POST or None,request.FILES or None,instance=course)
    if request.method=='POST' and form.is_valid():
        obj=form.save(commit=False); obj.status=Course.Status.DRAFT; obj.save(); messages.success(request,'Course updated.')
        return redirect('instructor_course_content',course_id=course.id)
    return render(request,'instructor/course_form.html',{'form':form,'heading':'Edit course','course':course})


@instructor_required
def course_content(request,course_id):
    course=get_object_or_404(Course,pk=course_id,instructor=request.user)
    sections=list(course.sections.prefetch_related('lessons__resources').all())
    total_lessons=sum(section.lessons.count() for section in sections)
    return render(request,'instructor/course_content.html',{'course':course,'sections':sections,'total_lessons':total_lessons})


@instructor_required
def section_create(request,course_id):
    course=get_object_or_404(Course,pk=course_id,instructor=request.user)
    form=SectionForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        section=form.save(commit=False)
        section.course=course
        section.save()
        messages.success(request,'Section added.')
        return redirect('instructor_course_content',course_id=course.id)
    return render(request,'instructor/simple_form.html',{'form':form,'heading':'Add section','cancel_url':'instructor_course_content','course_id':course.id})


@instructor_required
def lesson_create(request,section_id):
    section=get_object_or_404(CourseSection,pk=section_id,course__instructor=request.user)
    form=LessonForm(request.POST or None,request.FILES or None)
    if request.method=='POST' and form.is_valid():
        lesson=form.save(commit=False)
        lesson.section=section
        lesson.save()
        messages.success(request,'Lesson/video added.')
        return redirect('instructor_course_content',course_id=section.course_id)
    return render(request,'instructor/simple_form.html',{'form':form,'heading':f'Add lesson to {section.title}','cancel_url':'instructor_course_content','course_id':section.course_id})


@instructor_required
def lesson_edit(request,lesson_id):
    lesson=get_object_or_404(Lesson,pk=lesson_id,section__course__instructor=request.user)
    form=LessonForm(request.POST or None,request.FILES or None,instance=lesson)
    if request.method=='POST' and form.is_valid():
        form.save(); messages.success(request,'Lesson updated.')
        return redirect('instructor_course_content',course_id=lesson.section.course_id)
    return render(request,'instructor/simple_form.html',{'form':form,'heading':f'Edit lesson in {lesson.section.title}','cancel_url':'instructor_course_content','course_id':lesson.section.course_id})


@instructor_required
@require_POST
def generate_description(request,course_id):
    course=get_object_or_404(Course,pk=course_id,instructor=request.user)
    try:
        client=ollama.Client(host=settings.OLLAMA_BASE_URL)
        response=ollama.chat(
            model='llama3.2:1b',
            messages=[{'role':'user','content':f'Write a course description for {course.title}'}],
        )
    except (ollama.ResponseError, httpx.HTTPError) as exc:
        messages.error(request,f'Unable to generate the course description: {exc}')
    else:
        course.description=response.message.content
        course.save(update_fields=['description','updated_at'])
        messages.success(request,'Llama generated the course description. Review it before submitting.')
    return redirect('instructor_course_edit',course_id=course.id)


@instructor_required
@require_POST
def submit_course(request,course_id):
    course=get_object_or_404(Course,pk=course_id,instructor=request.user)
    if not course.sections.exists() or not Lesson.objects.filter(section__course=course).exists():
        messages.error(request,'Add at least one section and lesson before submitting.')
    elif not course.description.strip():
        messages.error(request,'Add a course description before submitting.')
    else:
        course.status=Course.Status.PENDING; course.rejection_reason=''; course.save(update_fields=['status','rejection_reason','updated_at'])
        messages.success(request,'Course submitted for Admin approval.')
    return redirect('instructor_courses')


@instructor_required
def instructor_students(request):
    enrollments=Enrollment.objects.filter(course__instructor=request.user,is_active=True).select_related('student','course').order_by('-enrolled_at')
    return render(request,'instructor/students.html',{'enrollments':enrollments})
