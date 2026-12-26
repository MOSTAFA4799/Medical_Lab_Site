from emails.models import Email

from .models import AccessRequirement, Course, Lesson, PublishStatus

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
