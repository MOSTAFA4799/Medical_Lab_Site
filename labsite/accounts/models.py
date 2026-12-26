from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _  #usage in translation btw other language
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.db.models.functions import Lower

# AbstractBaseUser : resposability{set-pass,check-pass,pass field,last-login,is-auth}
#PermissionsMixin : resposability{ is-superuser,has-perm,groups,user-permission }
#BaseUserManager : create user  ,normalize emeail{return after @ small letters}


     # class for user creation

class CustomAccountManager(BaseUserManager):

    @classmethod
    def normalize_email(cls, email):
        """Strip spaces and lowercase the whole address."""
        email = email or ""
        return email.strip().lower()

    def create_user(self, email, user_name, first_name, password=None, **other_fields):
        """Create and save a regular user."""
        if not email:
            raise ValueError(_("Users must have an email address"))
        email = self.normalize_email(email)
        user = self.model(
            email=email,
            user_name=user_name,
            first_name=first_name,
            **other_fields,
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, user_name, first_name, password, **other_fields):
        """Create and save a superuser."""
        other_fields.setdefault("is_staff", True)
        other_fields.setdefault("is_superuser", True)
        other_fields.setdefault("is_active", True)

        if other_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if other_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        if other_fields.get("is_active") is not True:
            raise ValueError("Superuser must have is_active=True.")

        return self.create_user(
            email=email,
            user_name=user_name,
            first_name=first_name,
            password=password,
            **other_fields,
        )


class NewAccount(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(_("email address"), unique=True)
    user_name = models.CharField(max_length=150, unique=True)
    first_name = models.CharField(max_length=100)
    start_date = models.DateTimeField(default=timezone.now)
    about = models.TextField(_("about"), max_length=500, blank=True)
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    objects = CustomAccountManager() # tell django that is a manager ;يمثل بوابه من خلال db

    USERNAME_FIELD = "user_name"
    REQUIRED_FIELDS = ["email", "first_name"]

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower("email"),
                name="unique_email_case_insensitive",
            ),
        ]

    def clean(self):
        super().clean()
        self.email = self.__class__.objects.normalize_email(self.email)

    def save(self, *args, **kwargs):
        self.email = self.__class__.objects.normalize_email(self.email)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.user_name

class ContributorApplication(models.Model):
    """A request to join the writing team."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        APPROVED = "approved", _("Approved")
        REJECTED = "rejected", _("Rejected")

    user = models.OneToOneField(NewAccount, on_delete=models.CASCADE, related_name="application")
    specialty = models.CharField(max_length=200)
    profile_url = models.URLField(blank=True)
    motivation = models.TextField(max_length=1000)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)  # also records when the rules were accepted
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} ({self.get_status_display()})"

    def approve(self):
        self.user.is_active = True
        self.user.save(update_fields=["is_active"])
        self._decide(self.Status.APPROVED)

    def reject(self):
        if not self.user.is_staff:
            self.user.is_active = False
            self.user.save(update_fields=["is_active"])
        self._decide(self.Status.REJECTED)

    def _decide(self, status):
        self.status = status
        self.decided_at = timezone.now()
        self.save(update_fields=["status", "decided_at"])
