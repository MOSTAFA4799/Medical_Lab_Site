from django.contrib import admin
from django.utils.html import format_html
from django.utils.safestring import mark_safe

import helpers

from .forms import CourseForm, LessonForm
from .models import Course, Enrollment, Lesson, LessonProgress


class LessonInline(admin.StackedInline):
    model = Lesson
    form = LessonForm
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
    form = CourseForm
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


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ["email", "course", "enrolled_at"]
    list_filter = ["course"]
    search_fields = ["email__email", "course__title"]
    readonly_fields = ["email", "course", "enrolled_at"]


@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):
    list_display = ["email", "lesson", "completed_at"]
    list_filter = ["lesson__course"]
    search_fields = ["email__email", "lesson__title"]
    readonly_fields = ["email", "lesson", "completed_at"]
