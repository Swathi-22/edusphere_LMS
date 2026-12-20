
from django.urls import path
from . import views
from . import admin_views

app_name = "accounts"


urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/',admin_views.dashboard,name='dashboard'),
    path('users/',admin_views.user_list,name='admin_users'),
    path('users/<int:user_id>/toggle-status/',admin_views.toggle_user_status,name='admin_toggle_user'),
    path('instructors/',admin_views.instructor_list,name='admin_instructors'),
    path('instructors/<int:user_id>/approve/',admin_views.approve_instructor,name='admin_approve_instructor'),
    path('instructors/<int:user_id>/reject/',admin_views.reject_instructor,name='admin_reject_instructor'),
    path('courses/',admin_views.course_list,name='admin_courses'),
    path('courses/<int:course_id>/review/',admin_views.course_review,name='admin_course_review'),
    path('courses/<int:course_id>/approve/',admin_views.approve_course,name='admin_approve_course'),
    path('courses/<int:course_id>/reject/',admin_views.reject_course,name='admin_reject_course'),
    path('categories/',admin_views.category_list,name='admin_categories'),
    path('categories/create/',admin_views.category_create,name='admin_category_create'),
    path('categories/<int:category_id>/update/',admin_views.category_update,name='admin_category_update'),
    path('categories/<int:category_id>/delete/',admin_views.category_delete,name='admin_category_delete'),
]