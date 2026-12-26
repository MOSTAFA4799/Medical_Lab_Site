from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import UserLoginForm

app_name = "accounts"

# Public sign-up only files an application: the account stays inactive until an admin approves it.
urlpatterns = [
    path("login/", auth_views.LoginView.as_view(
        template_name="accounts/login.html", authentication_form=UserLoginForm), name="login"),
    path("join/", views.join, name="join"),
    path("join/done/", views.join_done, name="join_done"),
    path("after-login/", views.after_login, name="after_login"),
    path("otp/", views.otp, name="otp"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
]
