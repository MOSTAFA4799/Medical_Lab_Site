import logging
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone
from django.utils.html import escape

from .models import Email, EmailVerificationEvent

logger = logging.getLogger(__name__)


def verify_email(email):
    """True if this email was deactivated by an admin (login not allowed)."""
    return Email.objects.filter(email=email, active=False).exists()


def get_verification_email_msg(verification_instance, as_html=False):
    if not isinstance(verification_instance, EmailVerificationEvent):
        return None
    verify_link = verification_instance.get_link()
    minutes = settings.EMAIL_TOKEN_EXPIRE_MINUTES
    if as_html:
        link = escape(verify_link)
        return (
            "<h1>Verify your email</h1>"
            f"<p><a href='{link}'>{link}</a></p>"
            f"<p>This link expires in {minutes} minutes and can be used once.</p>"
        )
    return (
        f"Verify your email with the following link:\n{verify_link}\n\n"
        f"This link expires in {minutes} minutes and can be used once."
    )


def _rate_limit_error(email):
    """Return an error message if this email requested links too often, else None."""
    now = timezone.now()
    recent = EmailVerificationEvent.objects.filter(email=email)

    cooldown = settings.EMAIL_TOKEN_COOLDOWN_SECONDS
    if recent.filter(timestamp__gte=now - timedelta(seconds=cooldown)).exists():
        return f"A link was just sent. Please wait {cooldown} seconds before trying again."

    if recent.filter(timestamp__gte=now - timedelta(hours=1)).count() >= settings.EMAIL_TOKEN_MAX_PER_HOUR:
        return "Too many login links requested. Please try again later."
    return None


def start_verification_event(email):
    """
    Create a login link for `email` and send it.

    Returns (verification_obj_or_None, sent: bool, error_message_or_None).
    """
    error = _rate_limit_error(email)
    if error:
        return None, False, error

    email_obj, _ = Email.objects.get_or_create(email=email)
    # Only the newest link should work: deactivate older unused links
    EmailVerificationEvent.objects.filter(email=email, expired=False).update(
        expired=True, expired_at=timezone.now(), active=False
    )
    obj = EmailVerificationEvent.objects.create(parent=email_obj, email=email)
    sent = send_verification_email(obj.id)
    if not sent:
        return obj, False, "We couldn't send the email right now. Please try again later."
    return obj, True, None


def send_verification_email(verify_obj_id):
    verify_obj = EmailVerificationEvent.objects.get(id=verify_obj_id)
    try:
        did_send = send_mail(
            subject="Your CourseHub login link",
            message=get_verification_email_msg(verify_obj, as_html=False),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[verify_obj.email],
            fail_silently=False,
            html_message=get_verification_email_msg(verify_obj, as_html=True),
        )
    except Exception:
        # Logged without the email address or the link (no personal data in logs)
        logger.exception("Sending verification email failed (event id=%s)", verify_obj_id)
        return False
    return bool(did_send)


def verify_token(token, max_attempts=4):
    """
    Check a login link token.

    A token works only once, and only within EMAIL_TOKEN_EXPIRE_MINUTES.
    Returns (did_verify: bool, message: str, email_obj_or_None).
    """
    obj = EmailVerificationEvent.objects.filter(token=token).select_related("parent").first()
    if obj is None:
        return False, "Invalid login link.", None

    now = timezone.now()
    obj.attempts += 1
    obj.last_attempt_at = now

    expires_at = obj.timestamp + timedelta(minutes=settings.EMAIL_TOKEN_EXPIRE_MINUTES)
    if obj.expired or not obj.active:
        obj.save(update_fields=["attempts", "last_attempt_at"])
        return False, "This login link was already used or replaced. Please request a new one.", None

    if now > expires_at:
        obj.expired, obj.expired_at, obj.active = True, now, False
        obj.save(update_fields=["attempts", "last_attempt_at", "expired", "expired_at", "active"])
        return False, "This login link has expired. Please request a new one.", None

    if obj.attempts > max_attempts:
        obj.expired, obj.expired_at, obj.active = True, now, False
        obj.save(update_fields=["attempts", "last_attempt_at", "expired", "expired_at", "active"])
        return False, "This login link was used too many times. Please request a new one.", None

    email_obj = obj.parent
    if email_obj is None or not email_obj.active:
        obj.save(update_fields=["attempts", "last_attempt_at"])
        return False, "This email can't be used to log in.", None

    # Success: the link is now used up (single use)
    obj.expired, obj.expired_at, obj.active = True, now, False
    obj.save(update_fields=["attempts", "last_attempt_at", "expired", "expired_at", "active"])
    return True, "Welcome! You are now logged in.", email_obj
