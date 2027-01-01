from django.conf import settings
from django.utils import translation


def site(request):
    """Brand and SEO values used by every template."""
    base = settings.SITE_URL or f"{request.scheme}://{request.get_host()}"
    path = request.path
    alternates = []
    prefix = f"/{translation.get_language()}/"
    if path.startswith(prefix):
        alternates = [(code, f"{base}/{code}/{path[len(prefix):]}") for code, _name in settings.LANGUAGES]
    user = request.user
    has_dashboard = bool(user.is_authenticated and (user.is_staff or user.is_superuser
                         or user.has_perm("library.review_post") or user.has_perm("library.proofread_post")))
    return {
        "HAS_DASHBOARD": has_dashboard,
        # A learner signed in with an email link (no staff account): the header offers "Sign out".
        "LEARNER_SIGNED_IN": bool(request.session.get("email_id")) and not request.user.is_authenticated,
        "SITE_NAME": settings.SITE_NAME,
        "SITE_BASE": base,
        "CONTACT_EMAIL": settings.CONTACT_EMAIL,
        "CANONICAL_URL": base + path,
        "ALTERNATES": alternates,
        "DEFAULT_ALTERNATE": alternates[0][1] if alternates else "",
    }
