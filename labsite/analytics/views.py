"""KPI report for staff. Access control is applied where the URL is registered."""

from datetime import timedelta

from django.db.models import Count, Sum
from django.shortcuts import render
from django.utils import timezone

from accounts.models import ContributorApplication
from library.models import Post, Sponsor

from .models import DailyPageStat, DailyVisitor

CHART_HEIGHT = 120


def _totals(since):
    return {
        "views": DailyPageStat.objects.filter(day__gte=since).aggregate(n=Sum("views"))["n"] or 0,
        "visitors": DailyVisitor.objects.filter(day__gte=since).count(),
    }


def kpis(request):
    today = timezone.localdate()
    month_start = today - timedelta(days=29)
    stats = DailyPageStat.objects.filter(day__gte=month_start)

    by_day = dict(stats.values_list("day").annotate(n=Sum("views")))
    visitors_by_day = dict(DailyVisitor.objects.filter(day__gte=month_start).values_list("day").annotate(n=Count("id")))
    peak = max(by_day.values(), default=0)
    days = []
    for i in range(30):
        day = month_start + timedelta(days=i)
        views = by_day.get(day, 0)
        height = round(CHART_HEIGHT * views / peak) if peak else 0
        days.append({"day": day, "views": views, "visitors": visitors_by_day.get(day, 0),
                     "x": i * 20, "y": CHART_HEIGHT - height, "height": height})

    totals = {"today": _totals(today), "week": _totals(today - timedelta(days=6)), "month": _totals(month_start)}
    month = totals["month"]
    sponsors = list(Sponsor.objects.all())
    impressions = sum(s.impressions for s in sponsors)
    clicks = sum(s.clicks for s in sponsors)
    return render(request, "dashboard/kpis.html", {
        "totals": totals,
        "per_visitor": round(month["views"] / month["visitors"], 1) if month["visitors"] else 0,
        "days": days,
        "peak": peak,
        "top_pages": stats.values("path").annotate(n=Sum("views")).order_by("-n")[:10],
        "top_sources": stats.exclude(source="").values("source").annotate(n=Sum("views")).order_by("-n")[:10],
        "published": Post.objects.published().count(),
        "waiting": Post.objects.filter(status=Post.Status.REVIEW).count(),
        "applications": ContributorApplication.objects.filter(status=ContributorApplication.Status.PENDING).count(),
        "sponsors": sponsors,
        "live_sponsors": Sponsor.live().count(),
        "ctr": round(100 * clicks / impressions, 1) if impressions else 0,
        "clicks": clicks,
        "impressions": impressions,
    })
