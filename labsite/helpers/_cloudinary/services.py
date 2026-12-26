from django.conf import settings
from django.template.loader import get_template


def get_cloudinary_image_object(
    instance,
    field_name="image",
    format=None,
    as_html=False,
    width=1200,
    sign_url=False,  # needed for frames of private videos
):
    """Return an image URL (or an <img> tag if as_html=True) for a Cloudinary field."""
    if not hasattr(instance, field_name):
        return ""
    image_object = getattr(instance, field_name)
    if not image_object:
        return ""
    image_options = {"width": width}
    if format is not None:
        image_options["format"] = format
    if sign_url:
        image_options["sign_url"] = True
    if as_html:
        return image_object.image(**image_options)
    return image_object.build_url(**image_options)


def get_cloudinary_video_object(
    instance,
    field_name="video",
    as_html=False,
    width=None,
    height=None,
    sign_url=False,  # required for private videos
    fetch_format="auto",
    quality="auto",
):
    """Return a video URL (or the player HTML from embed.html if as_html=True)."""
    if not hasattr(instance, field_name):
        return ""
    video_object = getattr(instance, field_name)
    if not video_object:
        return ""
    video_options = {
        "sign_url": sign_url,
        "fetch_format": fetch_format,
        "quality": quality,
    }
    if width is not None:
        video_options["width"] = width
    if height is not None:
        video_options["height"] = height
    if height and width:
        video_options["crop"] = "limit"
    url = video_object.build_url(**video_options)
    if as_html:
        tmpl = get_template("embed.html")
        return tmpl.render(
            {
                "video_url": url,
                "cloud_name": settings.CLOUDINARY_CLOUD_NAME,
                "base_color": "#0A6C74",
            }
        )
    return url
