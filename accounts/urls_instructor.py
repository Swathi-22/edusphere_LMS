from django.urls import path
from . import views_instructor as v


urlpatterns=[
 path('dashboard/',v.instructor_dashboard,name='instructor_dashboard'),
 path('courses/',v.instructor_courses,name='instructor_courses'),
 path('courses/create/',v.course_create,name='instructor_course_create'),
 path('courses/<int:course_id>/edit/',v.course_edit,name='instructor_course_edit'),
 path('courses/<int:course_id>/content/',v.course_content,name='instructor_course_content'),
 path('courses/<int:course_id>/sections/add/',v.section_create,name='instructor_section_create'),
 path('sections/<int:section_id>/lessons/add/',v.lesson_create,name='instructor_lesson_create'),
 path('lessons/<int:lesson_id>/edit/',v.lesson_edit,name='instructor_lesson_edit'),
 path('courses/<int:course_id>/generate-description/',v.generate_description,name='instructor_generate_description'),
 path('courses/<int:course_id>/submit/',v.submit_course,name='instructor_submit_course'),
 path('students/',v.instructor_students,name='instructor_students'),
]
