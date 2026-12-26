"""First-party, cookie-free visit counting. No IP address or user agent is stored."""

from django.db import models


class DailyPageStat(models.Model):
    day = models.DateField()
    path = models.CharField(max_length=250)
    source = models.CharField(max_length=100, blank=True, help_text="Referring site, empty for direct visits")
    views = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["day", "path", "source"], name="pagestat_unique")]


class DailyVisitor(models.Model):
    """One row per visitor per day, keyed by a salted hash that differs every day."""

    day = models.DateField()
    digest = models.CharField(max_length=64)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["day", "digest"], name="visitor_unique_per_day")]
