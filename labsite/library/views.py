from django.core.paginator import Paginator
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, redirect, render

from analytics.utils import is_real_visitor

from .models import Category, LabTest, Post, Sponsor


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
    sponsor = Sponsor.live().order_by("?").first()
    if sponsor and request.method == "GET" and is_real_visitor(request):
        Sponsor.objects.filter(pk=sponsor.pk).update(impressions=F("impressions") + 1)
    return render(request, "library/detail.html", {"post": post, "sponsor": sponsor})


def test_list(request):
    q = request.GET.get("q", "").strip()[:100]
    tests = LabTest.objects.filter(is_published=True)
    if q:
        tests = tests.filter(Q(name_en__icontains=q) | Q(name_ar__icontains=q) | Q(specimen__icontains=q))
    return render(request, "library/test_list.html", {"tests": tests, "q": q})


def test_detail(request, slug):
    test = get_object_or_404(LabTest.objects.prefetch_related("related_posts"), slug=slug, is_published=True)
    related = test.related_posts.published()
    return render(request, "library/test_detail.html", {"test": test, "related": related})


def sponsor_click(request, pk):
    sponsor = get_object_or_404(Sponsor.live(), pk=pk)
    if is_real_visitor(request):
        Sponsor.objects.filter(pk=sponsor.pk).update(clicks=F("clicks") + 1)
    return redirect(sponsor.url)  # URL is set by staff in the admin, never taken from the request
