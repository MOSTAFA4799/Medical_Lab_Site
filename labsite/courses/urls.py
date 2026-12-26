from django.urls import path

from . import views

urlpatterns = [
    path("", views.course_list_view, name="course_list"),
    path("<slug:course_id>/", views.course_detail_view, name="course_detail"),
    path("<slug:course_id>/enroll/", views.enroll_view, name="course_enroll"),
    path(
        "<slug:course_id>/lessons/<slug:lesson_id>/",
        views.lesson_detail_view,
        name="lesson_detail",
    ),
    path(
        "<slug:course_id>/lessons/<slug:lesson_id>/complete/",
        views.lesson_complete_view,
        name="lesson_complete",
    ),
]
