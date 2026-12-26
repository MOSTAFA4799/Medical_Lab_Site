from django.conf import settings
from django.db import connection
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render

from courses import services as course_services
from library.models import Post


def home(request):
    posts = Post.objects.published().select_related("author").prefetch_related("categories")
    return render(request, "home.html", {
        "latest": posts[:6],
        "videos": posts.filter(kind=Post.Kind.VIDEO)[:3],
        "audio": posts.filter(kind=Post.Kind.AUDIO)[:3],
        "featured_courses": course_services.get_publish_courses()[:3],
    })


def healthz(request):
    """Liveness plus a real DB round trip."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        return JsonResponse({"status": "db_down"}, status=503)
    return JsonResponse({"status": "ok"})


def robots(request):
    base = settings.SITE_URL or f"{request.scheme}://{request.get_host()}"
    lines = ["User-agent: *"]
    for lang, _name in settings.LANGUAGES:
        lines += [f"Disallow: /{lang}/dashboard/", f"Disallow: /{lang}/write/",
                  f"Disallow: /{lang}/accounts/login/", f"Disallow: /{lang}/accounts/otp/"]
    lines.append(f"Sitemap: {base}/sitemap.xml")
    body = "\n".join(lines) + "\n"
    return HttpResponse(body, content_type="text/plain")
