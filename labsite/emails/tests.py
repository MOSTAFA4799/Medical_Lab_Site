from datetime import timedelta

from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone

from . import services
from .models import Email, EmailVerificationEvent

EMAIL_SETTINGS = dict(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEFAULT_FROM_EMAIL="noreply@example.com",
    EMAIL_ADDRESS="noreply@example.com",
    EMAIL_TOKEN_EXPIRE_MINUTES=30,
    EMAIL_TOKEN_COOLDOWN_SECONDS=60,
    EMAIL_TOKEN_MAX_PER_HOUR=5,
)


@override_settings(**EMAIL_SETTINGS)
class EmailLoginTests(TestCase):
    """Run with:  python manage.py test emails"""

    def start(self, address="student@example.com"):
        obj, sent, error = services.start_verification_event(address)
        self.assertTrue(sent, error)
        return obj

    def test_login_link_is_emailed(self):
        obj = self.start()
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(str(obj.token), mail.outbox[0].body)

    def test_valid_link_logs_in_and_rotates_session(self):
        obj = self.start()
        self.client.get("/en/")  # create a session first
        old_key = self.client.session.session_key
        response = self.client.get(f"/verify/{obj.token}/")
        self.assertRedirects(response, "/en/courses/", fetch_redirect_response=False)
        self.assertEqual(self.client.session["email_id"], str(obj.parent.id))
        self.assertNotEqual(self.client.session.session_key, old_key)

    def test_link_works_only_once(self):
        obj = self.start()
        self.client.get(f"/verify/{obj.token}/")
        self.client.session.flush()
        second = services.verify_token(obj.token)
        self.assertFalse(second[0])

    def test_expired_link_is_rejected(self):
        obj = self.start()
        EmailVerificationEvent.objects.filter(pk=obj.pk).update(
            timestamp=timezone.now() - timedelta(minutes=31)
        )
        did_verify, msg, _ = services.verify_token(obj.token)
        self.assertFalse(did_verify)
        self.assertIn("expired", msg)

    def test_failed_link_redirects_to_login_page(self):
        response = self.client.get("/verify/00000000-0000-4000-8000-000000000000/")
        self.assertRedirects(response, "/en/student/login/", fetch_redirect_response=False)
        self.assertNotIn("email_id", self.client.session)

    def test_new_link_replaces_old_link(self):
        first = self.start()
        EmailVerificationEvent.objects.filter(pk=first.pk).update(
            timestamp=timezone.now() - timedelta(minutes=2)
        )
        second = self.start()
        self.assertFalse(services.verify_token(first.token)[0])
        self.assertTrue(services.verify_token(second.token)[0])

    def test_cooldown_blocks_rapid_requests(self):
        self.start()
        obj, sent, error = services.start_verification_event("student@example.com")
        self.assertFalse(sent)
        self.assertIn("wait", error)
        self.assertEqual(len(mail.outbox), 1)

    def test_inactive_email_cannot_log_in(self):
        obj = self.start()
        Email.objects.filter(pk=obj.parent_id).update(active=False)
        self.assertFalse(services.verify_token(obj.token)[0])

    def test_tokens_are_random_uuid4(self):
        obj = self.start()
        self.assertEqual(obj.token.version, 4)

    def test_hx_login_requires_htmx(self):
        response = self.client.post("/hx/login/", {"email": "a@example.com"})
        self.assertEqual(response.status_code, 302)

    def test_hx_login_sends_email(self):
        response = self.client.post(
            "/hx/login/", {"email": "A@Example.com"}, HTTP_HX_REQUEST="true"
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Check your inbox")
        self.assertEqual(mail.outbox[0].to, ["a@example.com"])

    def test_logout(self):
        session = self.client.session
        session["email_id"] = "1"
        session.save()
        response = self.client.post("/hx/logout/", HTTP_HX_REQUEST="true")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("email_id", self.client.session)
