from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.db import models

from .models import ContributorApplication, NewAccount
from django.forms import Textarea


@admin.register(NewAccount)
class NewAccountAdmin(UserAdmin):
    model = NewAccount

    ordering = ("-start_date",)
    list_display = ("user_name", "email", "first_name", "is_active", "is_staff")
    list_filter = ("is_active", "is_staff", "is_superuser")
    search_fields = ("user_name", "email", "first_name")
    readonly_fields = ("start_date", "last_login")

    # Edit-user page
    fieldsets = (
        (None, {"fields": ("user_name", "email", "first_name", "password")}),
        ("Profile", {"fields": ("about",)}),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Important dates", {"fields": ("last_login", "start_date")}),
    )   
    formfield_overrides = {
         models.TextField: {"widget": Textarea(attrs={"rows": 10, "cols": 40})},
            }

    # Add-user page
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("user_name", "email", "first_name", "password1", "password2","is_active","is_staff"),
            },
        ),
    )

@admin.register(ContributorApplication)
class ContributorApplicationAdmin(admin.ModelAdmin):
    list_display = ("user", "specialty", "status", "created_at")
    list_filter = ("status",)
    readonly_fields = ("user", "specialty", "profile_url", "motivation", "status", "created_at", "decided_at")
    actions = ["approve", "reject"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Approve: activate the writer account", permissions=["change"])
    def approve(self, request, queryset):
        for application in queryset.select_related("user"):
            application.approve()

    @admin.action(description="Reject: keep the account inactive", permissions=["change"])
    def reject(self, request, queryset):
        for application in queryset.select_related("user"):
            application.reject()
