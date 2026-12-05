from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

from .models import Result, Lesson, KeyStat, Room, RoomPlayer

admin.site.site_header = "TypeZee Admin"
admin.site.index_title = "Dashboard"

admin.site.unregister(User)


@admin.register(User)
class TypeZeeUserAdmin(UserAdmin):
    list_display = ("username", "first_name", "email", "is_active", "date_joined", "last_login")
    ordering = ("-date_joined",)


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ("user", "wpm", "accuracy", "duration", "language")
    list_filter = ("language", "duration")
    search_fields = ("user__username",)


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ("title", "language")
    list_filter = ("language",)
    search_fields = ("title",)


@admin.register(KeyStat)
class KeyStatAdmin(admin.ModelAdmin):
    list_display = ("user", "key", "attempts", "errors")
    search_fields = ("user__username",)


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ("code", "host", "status")
    list_filter = ("status",)
    search_fields = ("code", "host__username")


@admin.register(RoomPlayer)
class RoomPlayerAdmin(admin.ModelAdmin):
    list_display = ("room", "user")
    search_fields = ("user__username",)