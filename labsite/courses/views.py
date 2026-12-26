from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

import helpers

from . import services


def course_list_view(request):
    queryset = services.get_publish_courses()
    context = {"object_list": queryset}
    return render(request, "courses/list.html", context)


def course_detail_view(request, course_id=None, *args, **kwargs):
    course_obj = services.get_course_detail(course_id=course_id)
    if course_obj is None:
        raise Http404
    lessons_queryset = services.get_course_lessons(course_obj)
    first_lesson = next((lesson for lesson in lessons_queryset if not lesson.is_coming_soon), None)
    email_obj = services.get_session_email(request)
    trackable = [lesson for lesson in lessons_queryset if not lesson.is_coming_soon]
    progress = services.get_course_progress(email_obj, course_obj, lessons=trackable)
    context = {
        "object": course_obj,
        "lessons_queryset": lessons_queryset,
        "first_lesson": first_lesson,
        "has_access": services.user_has_course_access(request, course_obj),
        "progress": progress,
        "completed_ids": progress["completed_ids"],
        "can_track": email_obj is not None,
    }
    return render(request, "courses/detail.html", context)


def lesson_detail_view(request, course_id=None, lesson_id=None, *args, **kwargs):
    lesson_obj = services.get_lesson_detail(course_id=course_id, lesson_id=lesson_id)
    if lesson_obj is None:
        raise Http404

    email_obj = services.get_session_email(request)
    context = {"object": lesson_obj, "can_track": email_obj is not None}

    if lesson_obj.is_coming_soon:
        return render(request, "courses/lesson-coming-soon.html", context)

    # Enforce Course.access / Lesson.can_preview BEFORE creating a signed video URL
    if not services.user_can_view_lesson(request, lesson_obj):
        return render(request, "courses/access-required.html", context, status=403)

    if lesson_obj.has_video:
        context["video_embed"] = helpers.get_cloudinary_video_object(
            lesson_obj,
            field_name="video",
            as_html=True,
            width=1250,
            sign_url=True,  # the video is private on Cloudinary
        )

    if email_obj is not None:
        context["is_complete"] = lesson_obj.id in services.completed_lesson_ids(email_obj, lesson_obj.course)
        context["progress"] = services.get_course_progress(email_obj, lesson_obj.course)

    return render(request, "courses/lesson.html", context)


def _require_email(request):
    """The verified email for progress actions, or None after flashing a message."""
    email_obj = services.get_session_email(request)
    if email_obj is None:
        messages.info(request, _("Sign in with your email to save your progress."))
    return email_obj


@require_POST
def enroll_view(request, course_id=None):
    course_obj = services.get_course_detail(course_id=course_id)
    if course_obj is None:
        raise Http404
    email_obj = _require_email(request)
    if email_obj is None:
        return redirect("login_page")
    if not services.user_has_course_access(request, course_obj):
        messages.info(request, _("This course is for members only."))
        return redirect(course_obj.get_absolute_url())
    services.enroll(email_obj, course_obj)
    next_lesson = services.get_course_progress(email_obj, course_obj)["next_lesson"]
    return redirect(next_lesson.get_absolute_url() if next_lesson else course_obj.get_absolute_url())


@require_POST
def lesson_complete_view(request, course_id=None, lesson_id=None):
    lesson_obj = services.get_lesson_detail(course_id=course_id, lesson_id=lesson_id)
    if lesson_obj is None or lesson_obj.is_coming_soon:
        raise Http404
    email_obj = _require_email(request)
    if email_obj is None:
        return redirect("login_page")
    # Same rule as watching the lesson: no progress on lessons the visitor can't open
    if not services.user_can_view_lesson(request, lesson_obj):
        return render(request, "courses/access-required.html", {"object": lesson_obj}, status=403)
    services.set_lesson_complete(email_obj, lesson_obj, complete=request.POST.get("complete") != "0")
    progress = services.get_course_progress(email_obj, lesson_obj.course)
    if request.POST.get("complete") != "0":
        if progress["finished"]:
            messages.success(request, _("Course complete. Well done!"))
        elif progress["next_lesson"]:
            return redirect(progress["next_lesson"].get_absolute_url())
    return redirect(lesson_obj.get_absolute_url())
