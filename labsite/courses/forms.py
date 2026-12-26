"""Forms shared by the staff dashboard and the admin for courses and lessons."""

from django import forms
from django.forms import inlineformset_factory
from django.utils.translation import gettext_lazy as _

import helpers

from .models import Course, Lesson

MEDIA_FIELDS = ("image", "thumbnail", "video")


class CloudinaryGuardMixin:
    """Disable the media upload fields when Cloudinary is not configured.

    CloudinaryFileField uploads while the form is validated, so without API keys a staff
    member would get a server error. Disabled fields keep the existing media untouched.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not helpers.cloudinary_configured():
            for name in MEDIA_FIELDS:
                if name in self.fields:
                    self.fields[name].disabled = True
                    self.fields[name].required = False
                    self.fields[name].help_text = _(
                        "Uploads are off: add the CLOUDINARY_* keys to the .env file first."
                    )


class CourseForm(CloudinaryGuardMixin, forms.ModelForm):
    class Meta:
        model = Course
        fields = ["title", "description", "status", "access", "course_category", "image"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}


class LessonForm(CloudinaryGuardMixin, forms.ModelForm):
    class Meta:
        model = Lesson
        fields = ["title", "description", "order", "status", "can_preview", "thumbnail", "video"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


LessonFormSet = inlineformset_factory(Course, Lesson, form=LessonForm, extra=1, can_delete=True)
