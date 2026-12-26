import logging
import re
from urllib.parse import urlsplit

from django.db import DatabaseError, transaction
from django.db.models import F
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import DailyPageStat, DailyVisitor
from .utils import client_ip

logger = logging.getLogger(__name__)

BOTS = re.compile(r"bot|crawl|spider|slurp|preview|monitor|curl|wget|python-|headless|facebookexternalhit", re.IGNORECASE)
# Only public content pages are counted.
PUBLIC = re.compile(r"^/(en|ar)/(library/.*|accounts/join/(done/)?)?$")


class PageViewMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if self._countable(request, response):
            try:
                with transaction.atomic():
                    self._record(request)
            except DatabaseError:
                logger.exception("Visit counting failed")  # never break the page for a statistic
        return response

    def _countable(self, request, response):
        agent = request.META.get("HTTP_USER_AGENT", "")
        return (
            request.method == "GET"
            and response.status_code == 200
            and PUBLIC.match(request.path_info) is not None
            and agent != ""
            and not BOTS.search(agent)
            and not getattr(getattr(request, "user", None), "is_staff", False)
        )

    def _record(self, request):
        day = timezone.localdate()
        try:
            host = urlsplit(request.META.get("HTTP_REFERER", "")).hostname or ""
        except ValueError:
            host = ""
        if host == request.get_host().split(":")[0]:
            host = ""  # internal navigation
        stat, _created = DailyPageStat.objects.get_or_create(day=day, path=request.path_info[:250], source=host[:100])
        DailyPageStat.objects.filter(pk=stat.pk).update(views=F("views") + 1)
        fingerprint = f"{day}|{client_ip(request)}|{request.META.get('HTTP_USER_AGENT', '')}"
        digest = salted_hmac("analytics.visitor", fingerprint, algorithm="sha256").hexdigest()
        DailyVisitor.objects.get_or_create(day=day, digest=digest)
