from django.contrib import admin

from .models import Category, LabTest, Post, PostBlock, PostEvent, Reference, Sponsor, Tag


class BlockInline(admin.StackedInline):
    model = PostBlock
    extra = 1


class ReferenceInline(admin.TabularInline):
    model = Reference
    extra = 1


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("slug", "kind", "audience", "status", "published_at", "author")
    list_filter = ("kind", "audience", "status")
    search_fields = ("title_en", "title_ar", "slug")
    prepopulated_fields = {"slug": ("title_en",)}
    inlines = [BlockInline, ReferenceInline]

    def save_model(self, request, obj, form, change):
        if not change and not obj.author_id:
            obj.author = request.user
        super().save_model(request, obj, form, change)


admin.site.register(Category, admin.ModelAdmin)
admin.site.register(Tag, admin.ModelAdmin)


@admin.register(LabTest)
class LabTestAdmin(admin.ModelAdmin):
    list_display = ("slug", "name_en", "name_ar", "unit", "is_published")
    search_fields = ("name_en", "name_ar", "slug")
    prepopulated_fields = {"slug": ("name_en",)}
    filter_horizontal = ("related_posts",)


@admin.register(Sponsor)
class SponsorAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "starts_on", "ends_on", "impressions", "clicks", "ctr")
    list_filter = ("is_active",)
    readonly_fields = ("impressions", "clicks")


@admin.register(PostEvent)
class PostEventAdmin(admin.ModelAdmin):
    """The history is a record: it can be read, never changed or deleted here."""

    list_display = ("post", "from_status", "to_status", "user", "created_at")
    list_filter = ("to_status",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
