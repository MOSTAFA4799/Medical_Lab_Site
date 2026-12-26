from django.urls import path

from . import writer

app_name = "writer"

urlpatterns = [
    path("", writer.home, name="home"),
    path("new/", writer.edit, name="new"),
    path("<int:pk>/", writer.edit, name="edit"),
]
