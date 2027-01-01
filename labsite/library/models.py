from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.translation import gettext_lazy as _

from .validators import validate_audio, validate_image, validate_video_url, video_embed_url


class BilingualMixin:
    """Return the field in the active language, falling back to the other one."""

    def bi(self, base):
        order = ("ar", "en") if translation.get_language() == "ar" else ("en", "ar")
        for lang in order:
            value = getattr(self, f"{base}_{lang}", "")
            if value:
                return value
        return ""


class Category(BilingualMixin, models.Model):
    slug = models.SlugField(unique=True)
    name_en = models.CharField(max_length=100)
    name_ar = models.CharField(max_length=100, blank=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name_en"]

    def __str__(self):
        return self.name_en

    @property
    def name(self):
        return self.bi("name")


class Tag(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=60)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class PostQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status=Post.Status.PUBLISHED, published_at__lte=timezone.now())


class Post(BilingualMixin, models.Model):
    class Kind(models.TextChoices):
        ARTICLE = "article", _("Article")
        VIDEO = "video", _("Video")
        AUDIO = "audio", _("Audio")
        GALLERY = "gallery", _("Images")
        SHORT = "short", _("Post")

    class Audience(models.TextChoices):
        GENERAL = "general", _("General readers")
        SCIENTIFIC = "scientific", _("Scientific")
        BOTH = "both", _("Everyone")

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        REVIEW = "rev", _("Pending review")
        CHANGES = "chg", _("Changes requested")
        PROOF = "prf", _("Proofreading")
        APPROVED = "apr", _("Approved")
        PUBLISHED = "pub", _("Published")

    slug = models.SlugField(max_length=200, unique=True)
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.ARTICLE)
    audience = models.CharField(max_length=12, choices=Audience.choices, default=Audience.BOTH)
    status = models.CharField(max_length=5, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateTimeField(null=True, blank=True, help_text="Future dates schedule the post.")

    title_en = models.CharField(max_length=250, blank=True)
    title_ar = models.CharField(max_length=250, blank=True)
    summary_en = models.CharField(max_length=500, blank=True)
    summary_ar = models.CharField(max_length=500, blank=True)

    cover = models.ImageField(upload_to="covers/%Y/%m/", blank=True, validators=[validate_image])
    cover_alt = models.CharField(max_length=250, blank=True)
    video_url = models.URLField(blank=True, validators=[validate_video_url])
    audio_file = models.FileField(upload_to="audio/%Y/%m/", blank=True, validators=[validate_audio])
    transcript_en = models.TextField(blank=True)
    transcript_ar = models.TextField(blank=True)

    categories = models.ManyToManyField(Category, blank=True, related_name="posts")
    tags = models.ManyToManyField(Tag, blank=True, related_name="posts")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="posts")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = PostQuerySet.as_manager()

    class Meta:
        ordering = ["-published_at", "-created_at"]
        permissions = [
            ("publish_post", "Legacy: publishing is now limited to administrators"),
            ("review_post", "Can review submitted posts"),
            ("proofread_post", "Can proofread posts"),
        ]
        indexes = [models.Index(fields=["status", "-published_at"], name="post_pub_idx")]
        constraints = [
            models.CheckConstraint(
                condition=~Q(status="pub") | Q(published_at__isnull=False),
                name="post_pub_has_date",
            ),
            models.CheckConstraint(
                condition=~Q(title_en="") | ~Q(title_ar=""),
                name="post_has_a_title",
            ),
        ]

    def __str__(self):
        return self.title or self.slug

    @property
    def title(self):
        return self.bi("title")

    @property
    def latest_note(self):
        """The newest reviewer note that asked for changes, shown to the author."""
        event = self.events.filter(to_status=self.Status.CHANGES).exclude(note="").order_by("-created_at", "-id").first()
        return event.note if event else ""

    @property
    def summary(self):
        return self.bi("summary")

    @property
    def transcript(self):
        return self.bi("transcript")

    @property
    def embed_url(self):
        return video_embed_url(self.video_url) if self.video_url else None

    def get_absolute_url(self):
        return reverse("library:detail", kwargs={"slug": self.slug})

    def clean(self):
        errors = {}
        if self.kind == self.Kind.VIDEO and not self.video_url:
            errors["video_url"] = _("Video posts need a YouTube or Vimeo link.")
        if self.kind == self.Kind.AUDIO and not self.audio_file:
            errors["audio_file"] = _("Audio posts need an audio file.")
        if self.cover and not self.cover_alt.strip():
            errors["cover_alt"] = _("Describe the cover image for screen readers.")
        if self.status == self.Status.PUBLISHED and not self.published_at:
            self.published_at = timezone.now()
        if not (self.title_en or self.title_ar):
            errors["title_en"] = _("Add a title in English or Arabic.")
        if errors:
            raise ValidationError(errors)


class PostBlock(BilingualMixin, models.Model):
    class Type(models.TextChoices):
        HEADING = "heading", _("Heading")
        PARAGRAPH = "paragraph", _("Paragraph")
        LIST = "list", _("Bullet list (one item per line)")
        IMAGE = "image", _("Image")
        NOTE = "note", _("Note")
        WARNING = "warning", _("Warning")
        QUOTE = "quote", _("Quote")

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="blocks")
    block_type = models.CharField(max_length=12, choices=Type.choices, default=Type.PARAGRAPH)
    order = models.PositiveIntegerField(default=0)
    audience = models.CharField(max_length=12, choices=Post.Audience.choices, default=Post.Audience.BOTH,
                                help_text="Show this block to everyone, or only in plain-language or scientific view.")
    text_en = models.TextField(blank=True)
    text_ar = models.TextField(blank=True)
    image = models.ImageField(upload_to="blocks/%Y/%m/", blank=True, validators=[validate_image])
    alt_text = models.CharField(max_length=250, blank=True)
    caption = models.CharField(max_length=250, blank=True)

    class Meta:
        ordering = ["order", "id"]
        indexes = [models.Index(fields=["post", "order"], name="block_order_idx")]

    def __str__(self):
        return f"{self.post_id}:{self.order}:{self.block_type}"

    @property
    def text(self):
        return self.bi("text")

    @property
    def items(self):
        return [line.strip() for line in self.text.splitlines() if line.strip()]

    def clean(self):
        if self.block_type == self.Type.IMAGE:
            errors = {}
            if not self.image:
                errors["image"] = _("Image blocks need an image.")
            if not self.alt_text.strip():
                errors["alt_text"] = _("Alt text is required for images.")
            if errors:
                raise ValidationError(errors)
        elif not (self.text_en.strip() or self.text_ar.strip()):
            raise ValidationError({"text_en": _("This block needs text in English or Arabic.")})


class Reference(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="references")
    authors = models.CharField(max_length=500)
    title = models.CharField(max_length=500)
    journal = models.CharField(max_length=250, blank=True)
    year = models.PositiveSmallIntegerField(null=True, blank=True)
    doi = models.CharField(max_length=255, blank=True)
    url = models.URLField(max_length=500, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        constraints = [
            models.UniqueConstraint(fields=["post", "doi"], condition=~Q(doi=""), name="ref_unique_doi_per_post"),
        ]

    def __str__(self):
        return f"{self.title} ({self.authors})"


class LabTest(BilingualMixin, models.Model):
    """Glossary entry for one laboratory test, with a reference range for the range strip."""

    slug = models.SlugField(unique=True)
    name_en = models.CharField(max_length=150, blank=True)
    name_ar = models.CharField(max_length=150, blank=True)
    specimen = models.CharField(max_length=100, blank=True, help_text="e.g. Whole blood (EDTA)")
    unit = models.CharField(max_length=30)
    ref_low = models.DecimalField(max_digits=10, decimal_places=3)
    ref_high = models.DecimalField(max_digits=10, decimal_places=3)
    scale_min = models.DecimalField(max_digits=10, decimal_places=3, help_text="Left end of the range strip")
    scale_max = models.DecimalField(max_digits=10, decimal_places=3, help_text="Right end of the range strip")
    range_note = models.CharField(max_length=250, blank=True, help_text="e.g. Adult women; ranges differ by lab")
    preparation_en = models.TextField(blank=True)
    preparation_ar = models.TextField(blank=True)
    meaning_en = models.TextField(blank=True, help_text="What high or low values can mean")
    meaning_ar = models.TextField(blank=True)
    is_published = models.BooleanField(default=False)
    related_posts = models.ManyToManyField(Post, blank=True, related_name="lab_tests")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name_en", "name_ar"]
        constraints = [
            models.CheckConstraint(condition=Q(ref_low__lt=models.F("ref_high")), name="labtest_range_ordered"),
            models.CheckConstraint(
                condition=Q(scale_min__lt=models.F("scale_max")) & Q(scale_min__lte=models.F("ref_low")) & Q(scale_max__gte=models.F("ref_high")),
                name="labtest_scale_covers_range",
            ),
            models.CheckConstraint(condition=~Q(name_en="") | ~Q(name_ar=""), name="labtest_has_name"),
        ]

    def __str__(self):
        return self.name or self.slug

    @property
    def name(self):
        return self.bi("name")

    @property
    def preparation(self):
        return self.bi("preparation")

    @property
    def meaning(self):
        return self.bi("meaning")

    def get_absolute_url(self):
        return reverse("library:test_detail", kwargs={"slug": self.slug})


class Sponsor(BilingualMixin, models.Model):
    """A paid placement. Shown with a "Sponsored" label and counted for reporting."""

    name = models.CharField(max_length=120)
    text_en = models.CharField(max_length=200)
    text_ar = models.CharField(max_length=200, blank=True)
    url = models.URLField(max_length=500)
    is_active = models.BooleanField(default=False)
    starts_on = models.DateField(default=timezone.localdate)
    ends_on = models.DateField(null=True, blank=True)
    impressions = models.PositiveIntegerField(default=0, editable=False)
    clicks = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def text(self):
        return self.bi("text")

    @property
    def ctr(self):
        return round(100 * self.clicks / self.impressions, 1) if self.impressions else 0

    @classmethod
    def live(cls):
        today = timezone.localdate()
        return cls.objects.filter(Q(ends_on__isnull=True) | Q(ends_on__gte=today), is_active=True, starts_on__lte=today)


class PostEvent(models.Model):
    """One row per status change: who moved a post, when, and why. Rows are never edited."""

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="events")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    from_status = models.CharField(max_length=5, choices=Post.Status.choices)
    to_status = models.CharField(max_length=5, choices=Post.Status.choices)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["post", "created_at"], name="postevent_post_idx")]

    def __str__(self):
        return f"{self.post_id}: {self.from_status} -> {self.to_status}"
