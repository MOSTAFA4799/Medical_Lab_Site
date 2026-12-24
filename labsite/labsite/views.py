from django.db import connection
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render

from library.models import Post


def home(request):
    posts = Post.objects.published().select_related("author").prefetch_related("categories")
    return render(request, "home.html", {
        "latest": posts[:6],
        "videos": posts.filter(kind=Post.Kind.VIDEO)[:3],
        "audio": posts.filter(kind=Post.Kind.AUDIO)[:3],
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
    body = "User-agent: *\nDisallow: /dashboard/\nDisallow: /accounts/\n"
    return HttpResponse(body, content_type="text/plain")
