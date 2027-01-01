from django.urls import path

from analytics.views import kpis

from courses import dashboard as course_dashboard

from . import dashboard

app_name = "dashboard"

urlpatterns = [
    path("", dashboard.home, name="home"),
    path("kpis/", dashboard.staff_required(kpis), name="kpis"),
    path("posts/new/", dashboard.post_edit, name="post_new"),
    path("posts/<int:pk>/", dashboard.post_edit, name="post_edit"),
    path("posts/<int:pk>/review/", dashboard.post_review, name="post_review"),
    path("posts/<int:pk>/move/", dashboard.post_transition, name="post_transition"),
    path("posts/<int:pk>/delete/", dashboard.post_delete, name="post_delete"),
    path("tests/", dashboard.test_list, name="test_list"),
    path("tests/new/", dashboard.test_edit, name="test_new"),
    path("tests/<int:pk>/", dashboard.test_edit, name="test_edit"),
    path("courses/", course_dashboard.course_list, name="course_list"),
    path("courses/new/", course_dashboard.course_edit, name="course_new"),
    path("courses/<int:pk>/", course_dashboard.course_edit, name="course_edit"),
    path("courses/<int:pk>/delete/", course_dashboard.course_delete, name="course_delete"),
]
