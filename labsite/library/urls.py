from django.urls import path

from . import views

app_name = "library"

urlpatterns = [
    path("", views.post_list, name="list"),
    path("tests/", views.test_list, name="test_list"),
    path("tests/<slug:slug>/", views.test_detail, name="test_detail"),
    path("sponsor/<int:pk>/", views.sponsor_click, name="sponsor_click"),
    path("<slug:slug>/", views.post_detail, name="detail"),
]
