from django.http import Http404
from django.shortcuts import render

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
    context = {
        "object": course_obj,
        "lessons_queryset": lessons_queryset,
        "first_lesson": first_lesson,
        "has_access": services.user_has_course_access(request, course_obj),
    }
    return render(request, "courses/detail.html", context)


def lesson_detail_view(request, course_id=None, lesson_id=None, *args, **kwargs):
    lesson_obj = services.get_lesson_detail(course_id=course_id, lesson_id=lesson_id)
    if lesson_obj is None:
        raise Http404

    context = {"object": lesson_obj}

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

    return render(request, "courses/lesson.html", context)
