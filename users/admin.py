from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from archive.models import ArchiveFile

from .models import User


class UserArchiveFileInline(admin.TabularInline):
    model = ArchiveFile
    extra = 0
    fields = ("title", "folder", "slug", "created_at")
    readonly_fields = fields


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Профиль архива", {"fields": ("display_name",)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Профиль архива", {"fields": ("display_name", "email")}),
    )
    inlines = [UserArchiveFileInline]
