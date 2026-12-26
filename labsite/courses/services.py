from emails.models import Email

from .models import AccessRequirement, Course, Enrollment, Lesson, LessonProgress, PublishStatus

VISIBLE_LESSON_STATUSES = [PublishStatus.PUBLISHED, PublishStatus.COMING_SOON]


def get_publish_courses():
    return Course.objects.filter(status=PublishStatus.PUBLISHED).order_by("-timestamp")


def get_course_detail(course_id=None):
    if course_id is None:
        return None
    return Course.objects.filter(status=PublishStatus.PUBLISHED, public_id=course_id).first()


def get_course_lessons(course_obj=None):
    if not isinstance(course_obj, Course):
        return Lesson.objects.none()
    return (
        course_obj.lesson_set.filter(
            course__status=PublishStatus.PUBLISHED,
            status__in=VISIBLE_LESSON_STATUSES,
        )
        .select_related("course")  # lesson.get_absolute_url() reads lesson.course
        .order_by("order", "-updated")
    )


def get_lesson_detail(course_id=None, lesson_id=None):
    if lesson_id is None or course_id is None:
        return None
    return (
        Lesson.objects.select_related("course")
        .filter(
            course__public_id=course_id,
            course__status=PublishStatus.PUBLISHED,
            status__in=VISIBLE_LESSON_STATUSES,
            public_id=lesson_id,
        )
        .first()
    )


def get_session_email(request):
    """The verified, active Email for this visitor, or None."""
    email_id = request.session.get("email_id")
    if not email_id:
        return None
    return Email.objects.filter(id=email_id, active=True).first()


def user_has_course_access(request, course_obj):
    """Does this visitor meet the course's access requirement?"""
    access = course_obj.access
    if access == AccessRequirement.ANYONE:
        return True
    if access == AccessRequirement.EMAIL_REQUIRED:
        return get_session_email(request) is not None
    if access == AccessRequirement.USER_REQUIRED:
        return request.user.is_authenticated
    return False


def user_can_view_lesson(request, lesson_obj):
    """Free-preview lessons are open to everyone; others follow the course rule."""
    if lesson_obj.can_preview:
        return True
    return user_has_course_access(request, lesson_obj.course)



# --- Enrollment and progress (keyed to the verified email in the session) ---------

def trackable_lessons(course_obj):
    """Lessons that count toward progress: visible and not 'coming soon'."""
    return [lesson for lesson in get_course_lessons(course_obj) if not lesson.is_coming_soon]


def completed_lesson_ids(email_obj, course_obj):
    if email_obj is None:
        return set()
    return set(
        LessonProgress.objects.filter(email=email_obj, lesson__course=course_obj)
        .values_list("lesson_id", flat=True)
    )


def get_course_progress(email_obj, course_obj, lessons=None):
    """Return dict(total, done, percent, completed_ids, next_lesson, enrolled)."""
    lessons = trackable_lessons(course_obj) if lessons is None else lessons
    done_ids = completed_lesson_ids(email_obj, course_obj)
    done = sum(1 for lesson in lessons if lesson.id in done_ids)
    total = len(lessons)
    next_lesson = next((lesson for lesson in lessons if lesson.id not in done_ids), None)
    enrolled = email_obj is not None and (
        Enrollment.objects.filter(email=email_obj, course=course_obj).exists() or done > 0
    )
    return {
        "total": total,
        "done": done,
        "percent": int(done * 100 / total) if total else 0,
        "completed_ids": done_ids,
        "next_lesson": next_lesson,
        "enrolled": enrolled,
        "finished": total > 0 and done == total,
    }


def enroll(email_obj, course_obj):
    Enrollment.objects.get_or_create(email=email_obj, course=course_obj)


def set_lesson_complete(email_obj, lesson_obj, complete=True):
    """Mark (or unmark) a lesson for this email. Marking also enrolls."""
    if complete:
        enroll(email_obj, lesson_obj.course)
        LessonProgress.objects.get_or_create(email=email_obj, lesson=lesson_obj)
    else:
        LessonProgress.objects.filter(email=email_obj, lesson=lesson_obj).delete()
