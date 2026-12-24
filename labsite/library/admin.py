from django.contrib import admin

from .models import Category, Post, PostBlock, Reference, Tag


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
