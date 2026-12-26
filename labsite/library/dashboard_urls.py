from django.urls import path

from analytics.views import kpis

from . import dashboard

app_name = "dashboard"

urlpatterns = [
    path("", dashboard.home, name="home"),
    path("kpis/", dashboard.staff_required(kpis), name="kpis"),
    path("posts/new/", dashboard.post_edit, name="post_new"),
    path("posts/<int:pk>/", dashboard.post_edit, name="post_edit"),
    path("posts/<int:pk>/delete/", dashboard.post_delete, name="post_delete"),
    path("tests/", dashboard.test_list, name="test_list"),
    path("tests/new/", dashboard.test_edit, name="test_new"),
    path("tests/<int:pk>/", dashboard.test_edit, name="test_edit"),
]
