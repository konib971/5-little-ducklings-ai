import uuid
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class VideoProject(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        PROCESSING = 'PROCESSING', 'Processing'
        COMPLETED = 'COMPLETED', 'Completed'
        FAILED = 'FAILED', 'Failed'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='video_projects')
    video_file = models.FileField(upload_to='videos/', blank=True, null=True)
    video_url = models.URLField(max_length=2000, blank=True, null=True)
    title = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    upload_date = models.DateTimeField(auto_now_add=True)
    duration_seconds = models.FloatField(null=True, blank=True)
    ai_raw_response = models.JSONField(null=True, blank=True)

    class Meta:
        ordering = ['-upload_date']

    def __str__(self):
        return self.title


class Character(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(VideoProject, on_delete=models.CASCADE, related_name='characters')
    internal_id = models.CharField(max_length=50)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['internal_id']
        unique_together = ['project', 'internal_id']

    def __str__(self):
        return f"{self.name} ({self.internal_id})"


class Scene(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(VideoProject, on_delete=models.CASCADE, related_name='scenes')
    order = models.IntegerField()
    start_time = models.CharField(max_length=20)
    end_time = models.CharField(max_length=20)
    location = models.CharField(max_length=255, blank=True)
    summary = models.TextField(blank=True)
    decor_description = models.TextField(blank=True)
    lighting_mood = models.TextField(blank=True)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"Scene {self.order} - {self.location}"


class Action(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    scene = models.ForeignKey(Scene, on_delete=models.CASCADE, related_name='actions')
    character = models.ForeignKey(Character, on_delete=models.CASCADE, related_name='actions')
    action_description = models.TextField()
    outfit_description = models.TextField(blank=True)
    continuity_note = models.TextField(blank=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f"{self.character.name} - {self.action_description[:50]}"
