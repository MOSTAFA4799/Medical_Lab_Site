import uuid

from django.conf import settings
from django.db import models


class Email(models.Model):
    email = models.EmailField(unique=True)
    active = models.BooleanField(default=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email


class Purchase(models.Model):
    # Not used yet (planned for paid courses).
    email = models.ForeignKey(Email, on_delete=models.SET_NULL, null=True)
    course = models.ForeignKey("courses.Course", on_delete=models.SET_NULL, null=True)


class EmailVerificationEvent(models.Model):
    parent = models.ForeignKey(Email, on_delete=models.SET_NULL, null=True)
    email = models.EmailField()
    active = models.BooleanField(default=True)
    # uuid4 is fully random. (uuid1 is built from the time + the server's
    # network card address, so it is partly predictable.)
    token = models.UUIDField(default=uuid.uuid4, db_index=True)
    attempts = models.IntegerField(default=0)
    last_attempt_at = models.DateTimeField(blank=True, null=True)
    expired = models.BooleanField(default=False)
    expired_at = models.DateTimeField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.email} ({self.timestamp:%Y-%m-%d %H:%M})"

    def get_link(self):
        return f"{settings.BASE_URL}/verify/{self.token}/"
