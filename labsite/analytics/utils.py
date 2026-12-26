import re

from django.conf import settings

BOTS = re.compile(r"bot|crawl|spider|slurp|preview|monitor|curl|wget|python-|headless|facebookexternalhit", re.IGNORECASE)


def is_real_visitor(request):
    """False for bots, unknown agents and staff, so they never inflate reports."""
    agent = request.META.get("HTTP_USER_AGENT", "")
    return bool(agent) and not BOTS.search(agent) and not getattr(getattr(request, "user", None), "is_staff", False)


def client_ip(request):
    """X-Forwarded-For is only trusted for the number of proxies we know are in front of the app."""
    hops = settings.TRUSTED_PROXY_COUNT
    if hops:
        chain = [p.strip() for p in request.META.get("HTTP_X_FORWARDED_FOR", "").split(",") if p.strip()]
        if len(chain) >= hops:
            return chain[-hops]
    return request.META.get("REMOTE_ADDR", "")
