"""URL configuration. Public pages are language-prefixed (/en/, /ar/)."""

from django.conf import settings
from django.conf.urls.static import static
from django.conf.urls.i18n import i18n_patterns
from django.contrib import admin
from django_otp.admin import OTPAdminSite
from django.contrib.sitemaps.views import sitemap
from django.http import HttpResponse
from django.urls import include, path

from library.sitemaps import SITEMAPS
from emails import views as email_views
from . import views

if settings.REQUIRE_STAFF_2FA:
    admin.site.__class__ = OTPAdminSite  # admin login also asks for the 6-digit code

urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    path("healthz", views.healthz, name="healthz"),
    path("robots.txt", views.robots, name="robots"),
    path("sitemap.xml", sitemap, {"sitemaps": SITEMAPS}, name="sitemap"),
    path("i18n/", include("django.conf.urls.i18n")),
    # Magic-link endpoints stay unprefixed so links already emailed keep working.
    path("hx/login/", email_views.email_token_login_view, name="email_token_login"),
    path("hx/logout/", email_views.logout_btn_hx_view, name="logout"),
    path("verify/<uuid:token>/", email_views.verify_email_token_view, name="verify_email_token"),
]

urlpatterns += i18n_patterns(
    path("", views.home, name="home"),
    path("library/", include("library.urls")),
    path("courses/", include("courses.urls")),
    path("student/login/", email_views.login_page_view, name="login_page"),
    path("accounts/", include("accounts.urls", namespace="accounts")),
    path("write/", include("library.writer_urls", namespace="writer")),
    path("dashboard/", include("library.dashboard_urls", namespace="dashboard")),
    prefix_default_language=True,
)

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
