from django.contrib import admin
from django.utils.html import format_html
from django.utils.safestring import mark_safe

import helpers

from .models import Course, Lesson


class LessonInline(admin.StackedInline):
    model = Lesson
    readonly_fields = ["public_id", "updated", "display_image", "display_video"]
    extra = 0

    @admin.display(description="Current image")
    def display_image(self, obj, *args, **kwargs):
        url = helpers.get_cloudinary_image_object(obj, field_name="thumbnail", width=300)
        if not url:
            return "-"
        return format_html('<img src="{}" style="max-width:300px;height:auto;" />', url)

    @admin.display(description="Current video")
    def display_video(self, obj, *args, **kwargs):
        video_embed_html = helpers.get_cloudinary_video_object(
            obj,
            as_html=True,
            field_name="video",
            width=550,
            sign_url=True,  # private video
        )
        return mark_safe(video_embed_html) if video_embed_html else "-"


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    inlines = [LessonInline]
    list_display = ["title", "status", "access", "course_category", "updated"]
    list_filter = ["status", "access", "course_category"]
    search_fields = ["title", "description"]
    fields = [
        "public_id",
        "title",
        "description",
        "status",
        "access",
        "course_category",
        "image",
        "display_image",
    ]
    readonly_fields = ["public_id", "display_image"]

    @admin.display(description="Current image")
    def display_image(self, obj, *args, **kwargs):
        url = obj.image_admin_url if obj else ""
        if not url:
            return "-"
        return format_html('<img src="{}" style="max-width:200px;height:auto;" />', url)
