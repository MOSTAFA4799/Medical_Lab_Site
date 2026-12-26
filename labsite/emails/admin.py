from django.contrib import admin

from .models import Email, EmailVerificationEvent


@admin.register(Email)
class EmailAdmin(admin.ModelAdmin):
    list_display = ["email", "active", "timestamp"]
    list_filter = ["active"]
    search_fields = ["email"]


@admin.register(EmailVerificationEvent)
class EmailVerificationEventAdmin(admin.ModelAdmin):
    list_display = ["email", "timestamp", "attempts", "expired"]
    list_filter = ["expired"]
    search_fields = ["email"]
    # The token is a login credential: never show it in the admin
    exclude = ["token"]
    readonly_fields = ["parent", "email", "attempts", "last_attempt_at", "expired_at", "timestamp"]
