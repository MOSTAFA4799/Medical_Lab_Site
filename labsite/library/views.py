from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import Category, Post


def post_list(request):
    qs = Post.objects.published().prefetch_related("categories")
    kind = request.GET.get("type", "")
    audience = request.GET.get("audience", "")
    category = request.GET.get("category", "")
    q = request.GET.get("q", "").strip()[:100]
    if kind in Post.Kind.values:
        qs = qs.filter(kind=kind)
    if audience in (Post.Audience.GENERAL, Post.Audience.SCIENTIFIC):
        qs = qs.filter(Q(audience=audience) | Q(audience=Post.Audience.BOTH))
    if category:
        qs = qs.filter(categories__slug=category)
    if q:
        qs = qs.filter(Q(title_en__icontains=q) | Q(title_ar__icontains=q) | Q(summary_en__icontains=q) | Q(summary_ar__icontains=q))
    page = Paginator(qs.distinct(), 12).get_page(request.GET.get("page"))
    return render(request, "library/list.html", {
        "page": page, "kinds": Post.Kind.choices, "categories": Category.objects.all(),
        "f": {"type": kind, "audience": audience, "category": category, "q": q},
    })


def post_detail(request, slug):
    post = get_object_or_404(
        Post.objects.published().select_related("author").prefetch_related("blocks", "references", "categories", "tags"),
        slug=slug,
    )
    return render(request, "library/detail.html", {"post": post})
