from django.urls import path

from . import views

urlpatterns = [
    path('doubt-clearance/', views.doubt_clearance, name='student_doubt_clearance'),
    path(
        'doubt-clearance/<int:doubt_id>/feedback/',
        views.doubt_feedback,
        name='student_doubt_feedback',
    ),
]
