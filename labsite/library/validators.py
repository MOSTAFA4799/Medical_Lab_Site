"""Upload and URL validation. Never trust the filename or the browser's content type."""

import re
from urllib.parse import parse_qs, urlparse

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

IMAGE_MAGIC = {b"\xff\xd8\xff": "jpg", b"\x89PNG\r\n\x1a\n": "png", b"RIFF": "webp", b"GIF8": "gif"}
AUDIO_MAGIC = (b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2", b"OggS", b"RIFF", b"fLaC")


def _head(f, n=16):
    pos = f.tell()
    f.seek(0)
    data = f.read(n)
    f.seek(pos)
    return data


def validate_image(f):
    if f.size > settings.MAX_IMAGE_UPLOAD_MB * 1024 * 1024:
        raise ValidationError(_("Image is larger than %(mb)s MB."), params={"mb": settings.MAX_IMAGE_UPLOAD_MB})
    head = _head(f)
    if not any(head.startswith(m) for m in IMAGE_MAGIC):
        raise ValidationError(_("Upload a JPG, PNG, WebP or GIF image."))


def validate_audio(f):
    if f.size > settings.MAX_AUDIO_UPLOAD_MB * 1024 * 1024:
        raise ValidationError(_("Audio file is larger than %(mb)s MB."), params={"mb": settings.MAX_AUDIO_UPLOAD_MB})
    if not f.name.lower().endswith((".mp3", ".ogg", ".wav", ".flac", ".m4a")):
        raise ValidationError(_("Upload an MP3, OGG, WAV, FLAC or M4A file."))
    if not _head(f).startswith(AUDIO_MAGIC) and b"ftyp" not in _head(f, 12):
        raise ValidationError(_("This file does not look like audio."))


_YT = re.compile(r"^[A-Za-z0-9_-]{11}$")


def video_embed_url(url):
    """Return a safe embed URL for a YouTube or Vimeo link, or None."""
    try:
        u = urlparse(url)
    except ValueError:
        return None
    host = (u.hostname or "").lower().removeprefix("www.")
    if u.scheme != "https":
        return None
    if host in ("youtube.com", "m.youtube.com"):
        vid = parse_qs(u.query).get("v", [""])[0]
        if not vid and u.path.startswith(("/embed/", "/shorts/")):
            vid = u.path.split("/")[2]
    elif host == "youtu.be":
        vid = u.path.lstrip("/")
    elif host in ("vimeo.com", "player.vimeo.com"):
        vid = u.path.rstrip("/").split("/")[-1]
        return f"https://player.vimeo.com/video/{vid}?dnt=1" if vid.isdigit() else None
    else:
        return None
    return f"https://www.youtube-nocookie.com/embed/{vid}" if _YT.match(vid or "") else None


def validate_video_url(value):
    if not video_embed_url(value):
        raise ValidationError(_("Use an https YouTube or Vimeo link."))
