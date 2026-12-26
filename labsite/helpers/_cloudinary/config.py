import cloudinary
from django.conf import settings


def cloudinary_init():
    options = {
        "cloud_name": settings.CLOUDINARY_CLOUD_NAME,
        "api_key": settings.CLOUDINARY_PUBLIC_API_KEY,
        "api_secret": settings.CLOUDINARY_SECRET_API_KEY,
        "secure": True,
    }
    # PythonAnywhere free accounts reach the internet only through a proxy
    if settings.CLOUDINARY_API_PROXY:
        options["api_proxy"] = settings.CLOUDINARY_API_PROXY
    cloudinary.config(**options)


def cloudinary_configured():
    """True when the three Cloudinary settings are present (uploads need all of them)."""
    return all([
        settings.CLOUDINARY_CLOUD_NAME,
        settings.CLOUDINARY_PUBLIC_API_KEY,
        settings.CLOUDINARY_SECRET_API_KEY,
    ])
