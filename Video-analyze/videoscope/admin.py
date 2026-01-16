from django.contrib import admin
from .models import VideoProject, Character, Scene, Action


class ActionInline(admin.TabularInline):
    model = Action
    extra = 0


class CharacterInline(admin.TabularInline):
    model = Character
    extra = 0


class SceneInline(admin.TabularInline):
    model = Scene
    extra = 0


@admin.register(VideoProject)
class VideoProjectAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'status', 'upload_date', 'duration_seconds']
    list_filter = ['status', 'upload_date']
    search_fields = ['title', 'user__username']
    inlines = [CharacterInline, SceneInline]
    readonly_fields = ['upload_date', 'ai_raw_response']


@admin.register(Character)
class CharacterAdmin(admin.ModelAdmin):
    list_display = ['name', 'internal_id', 'project']
    list_filter = ['project']
    search_fields = ['name', 'internal_id', 'description']


@admin.register(Scene)
class SceneAdmin(admin.ModelAdmin):
    list_display = ['project', 'order', 'start_time', 'end_time', 'location']
    list_filter = ['project']
    search_fields = ['location', 'summary']
    inlines = [ActionInline]


@admin.register(Action)
class ActionAdmin(admin.ModelAdmin):
    list_display = ['character', 'scene', 'action_description', 'outfit_description']
    list_filter = ['scene__project', 'character']
    search_fields = ['action_description', 'outfit_description', 'continuity_note']
