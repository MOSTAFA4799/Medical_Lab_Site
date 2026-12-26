import uuid

import helpers
from django.db import models
from django.urls import reverse
from django.utils.text import slugify
from cloudinary.models import CloudinaryField
""" 
-Courses:
        -title
        -description
        -thumbnail
        -access:
            -anyone
            -email required
            -user required
        -status:
             -draft
             -published
             -comingsoon    
"""
"""
shell:
 -from courses.models import Course 
 -obj=Course.objects.first()
 -obj=Course.objects.all()
 -obj.image
 -obj.image.url



"""


helpers.cloudinary_init()



class AccessRequirement(models.TextChoices):
    ANYONE = 'anyone', 'Anyone'
    EMAIL_REQUIRED = 'email_required', 'Email Required'
    USER_REQUIRED = 'user_required', 'User Required'

class PublishStatus(models.TextChoices):
    DRAFT = 'draft', 'Draft'
    PUBLISHED = 'pub', 'Published'
    COMING_SOON = 'soon', 'Coming Soon'

class CourseCategoryStatus(models.TextChoices):
    MICROBIOLOGY = 'microbiology','Microbiology'
    CLINICAL = 'clinical' , 'Clinical'

def handel_upload(isntance, filename):
    # Kept only because migration 0001 references it (old ImageField).
    return f"{filename}"

def generate_public_id(instance,*args, **kwargs):
    title = instance.title
    unique_id = str(uuid.uuid4()).replace("-","")[:5]

    if not title:
        return unique_id
    slug = slugify(title)
    unique_id_short = unique_id[:5]
    return f"{slug}-{unique_id_short}"
   

# def get_public_id_prefix(instance,*args, **kwargs):
#     print(*args, **kwargs)
#     title = instance.title
#     if title:
#         slug = slugify(title)
#         unique_id = str(uuid.uuid4()).replace("-","")[:5]
#         return f"courses/{slug}"
#     if instance.id:
#         return f"courses/{instance.id}"
#     return "courses"
def get_public_id_prefix(instance,*args, **kwargs):
    if hasattr(instance , 'storage_path'):
        # Stable Cloudinary folder: must not change with the page URL or language prefix.
        return instance.storage_path
    public_id = instance.public_id
    model_class = instance.__class__
    model_name = model_class.__name__
    model_name_slug = slugify(model_name)

    if not public_id:
        return f"{model_name_slug}"

    return f"{model_name_slug}/{public_id}"

# def get_display_name(instance,*args, **kwargs):
#     print(*args, **kwargs)
#     title = instance.title
#     if title:
#         return title
#     return "Course Upload"

def get_display_name(instance,is_thumbnail = False,*args, **kwargs):
    if hasattr(instance,'get_display_name'):
        return instance.get_display_name()
    elif hasattr(instance,'title'):
        return instance.title
    model_class = instance.__class__
    model_name = model_class.__name__
    return f"{model_name} Upload"

# def get_thumbnail_display_name = lambda isinstance : get_display_name(isinstance,is_thumbnail = True)


class Course(models.Model):
    title = models.CharField(max_length=120 ,blank=True,null=True)
    description = models.TextField()
    #image = models.ImageField(upload_to=handel_upload , blank=True,null=True)
    image = CloudinaryField("image" , 
                            null=True,public_id_prefix = get_public_id_prefix,
                            display_name = get_display_name,
                            tags= ['course','thumbnail'])
    public_id = models.CharField(max_length=130 , blank=True , null=True,db_index=True)
    status = models.CharField(max_length=11, choices=PublishStatus.choices,default=PublishStatus.DRAFT)
    access = models.CharField(max_length=14, choices=AccessRequirement.choices,default=AccessRequirement.EMAIL_REQUIRED)
    course_category = models.CharField(max_length=12,choices=CourseCategoryStatus.choices,default=CourseCategoryStatus.CLINICAL)
    timestamp = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    def save(self,*args, **kwargs):
        # befor save
        if self.public_id == "" or self.public_id is None:
            self.public_id = generate_public_id(self)
        super().save(*args, **kwargs)
        #after save

    def __str__(self):
        return self.title or f"Course {self.pk}"

    def get_absolute_url(self):
        return self.path

    @property
    def storage_path(self):
        return f"courses/{self.public_id}"

    @property
    def path(self):
        return reverse("course_detail", args=[self.public_id])

    def get_display_name(self):
        return f"{self.title} - Course"

    def get_thumbnail(self):
        if not self.image:
            return None
        return helpers.get_cloudinary_image_object(
            self,
            field_name= 'image',
            as_html=True,
            width=382
        )
    def get_display_image(self):
           if not self.image:
                       return None
           return helpers.get_cloudinary_image_object(
               self,
               field_name= 'image',
               as_html=False,
               width=750
           )
    
    @property
    def is_published(self):
        return self.status == PublishStatus.PUBLISHED

    @property
    def is_coming_soon(self):
        return self.status == PublishStatus.COMING_SOON

    @property
    def image_admin_url(self):
       return helpers.get_cloudinary_image_object(
            self,
            field_name= "image",
            as_html = False,
            width=200
            )
       


"""
lessons:
    -title
    -description
    -vedio
    -status
    -category
"""


# lesson.object.all()
#lesson.object.first()
# course_obj = course.object.first()
# lesson.object.filter(my_related_object__id = course.object.id)


class Lesson(models.Model):
    course = models.ForeignKey(Course,on_delete=models.CASCADE) # or parent if you prefer
    public_id = models.CharField(max_length=130 , blank=True , null=True)
    title = models.CharField(max_length=120 ,blank=True,null=True)
    description = models.TextField()
    thumbnail = CloudinaryField("image",
                                public_id_prefix = generate_public_id,
                                display_name = get_display_name,
                                tags = ['image','thumbnail' , 'lesson'],
                                blank = True , null= True)
    video    = CloudinaryField("video",
                                    public_id_prefix = generate_public_id,
                                    display_name = get_display_name,
                                    tags = ['video', 'lesson'],
                                    type = 'private',
                                    blank = True , null= True,
                                    resource_type = "video")
    order = models.PositiveIntegerField(default=0)
    can_preview = models.BooleanField(default=False , help_text="if user dose not have access this"\
    "course , can they see this?")
    status = models.CharField(max_length=11, choices=PublishStatus.choices,default=PublishStatus.DRAFT)
    timestamp = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    
    class Meta:
        ordering = ['order', '-updated']


    def __str__(self):
        return self.title or f"Lesson {self.pk}"

    def save(self, *args, **kwargs):
        if self.public_id == "" or self.public_id is None:
            self.public_id = generate_public_id(self)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return self.path

    @property
    def path(self):
        return reverse("lesson_detail", args=[self.course.public_id, self.public_id])

    def get_display_name(self):
        return f"{self.title} - {self.course.get_display_name()}"
    @property
    def is_coming_soon(self):
         return self.status == PublishStatus.COMING_SOON 
    @property
    def has_video(self):
        return bool(self.video)
    def get_thumbnail(self):
        """<img> tag: the lesson thumbnail, or a frame taken from the video."""
        width = 382
        if self.thumbnail:
            return helpers.get_cloudinary_image_object(
                self, field_name="thumbnail", format="jpg", as_html=True, width=width
            )
        if self.video:
            # Private video -> the frame URL must be signed too
            return helpers.get_cloudinary_image_object(
                self, field_name="video", format="jpg", as_html=True, width=width, sign_url=True
            )
        return ""


class Enrollment(models.Model):
    """A verified email that started a course. Created on the first completed lesson or "Start"."""

    email = models.ForeignKey("emails.Email", on_delete=models.CASCADE, related_name="enrollments")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="enrollments")
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["email", "course"], name="unique_enrollment")]
        ordering = ["-enrolled_at"]

    def __str__(self):
        return f"{self.email} in {self.course}"


class LessonProgress(models.Model):
    """One row per (verified email, lesson) the learner marked complete."""

    email = models.ForeignKey("emails.Email", on_delete=models.CASCADE, related_name="lesson_progress")
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="progress")
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["email", "lesson"], name="unique_lesson_progress")]
        verbose_name_plural = "lesson progress"

    def __str__(self):
        return f"{self.email} completed {self.lesson}"
