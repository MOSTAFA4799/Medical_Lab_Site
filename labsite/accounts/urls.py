from django.contrib.auth import views as auth_views
from django.urls import path

from .forms import UserLoginForm

app_name = "accounts"

# Staff only: there is deliberately no public registration.
urlpatterns = [
    path("login/", auth_views.LoginView.as_view(
        template_name="accounts/login.html", authentication_form=UserLoginForm), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
]
