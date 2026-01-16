"""
VideoScope Data Models

Django models for storing video analysis results.
Based on PRD.md specifications.
"""

import uuid
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class VideoProject(models.Model):
    """
    Main project model representing an uploaded video and its analysis status.
    """
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='video_projects')
    video_file = models.FileField(upload_to='videos/')
    title = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    upload_date = models.DateTimeField(auto_now_add=True)
    duration_seconds = models.FloatField(null=True, blank=True)
    ai_raw_response = models.JSONField(null=True, blank=True, help_text="Raw JSON output from Gemini for backup")
    
    class Meta:
        ordering = ['-upload_date']
        verbose_name = 'Video Project'
        verbose_name_plural = 'Video Projects'
    
    def __str__(self):
        return f"{self.title} ({self.status})"


class Character(models.Model):
    """
    Represents a unique character identified in the video.
    
    Note: This stores the Identity. If a character changes clothes,
    they remain as one row in this table with their visual traits.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(VideoProject, on_delete=models.CASCADE, related_name='characters')
    internal_id = models.CharField(max_length=50, help_text="Mapped from AI response (e.g., 'c1', 'char_01')")
    name = models.CharField(max_length=255, help_text="e.g., 'The Detective', 'Police Officer'")
    description = models.TextField(blank=True, help_text="Physical features: 'Tall, brown hair, scar on cheek'")
    
    class Meta:
        ordering = ['internal_id']
        verbose_name = 'Character'
        verbose_name_plural = 'Characters'
        unique_together = ['project', 'internal_id']
    
    def __str__(self):
        return f"{self.name} ({self.internal_id})"


class Scene(models.Model):
    """
    Represents a scene segment in the video with timestamps.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(VideoProject, on_delete=models.CASCADE, related_name='scenes')
    order = models.IntegerField(help_text="Scene order in the video")
    start_time = models.CharField(max_length=20, help_text="e.g., '00:00:15'")
    end_time = models.CharField(max_length=20)
    location = models.CharField(max_length=255, help_text="e.g., 'Kitchen', 'Office'")
    summary = models.TextField(blank=True)
    
    class Meta:
        ordering = ['order']
        verbose_name = 'Scene'
        verbose_name_plural = 'Scenes'
    
    def __str__(self):
        return f"Scene {self.order}: {self.location} ({self.start_time} - {self.end_time})"


class Action(models.Model):
    """
    Represents a character's appearance and action within a scene.
    
    Also known as CharacterAppearance - links a Character to a Scene
    with details about what they're doing and wearing.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    scene = models.ForeignKey(Scene, on_delete=models.CASCADE, related_name='actions')
    character = models.ForeignKey(Character, on_delete=models.CASCADE, related_name='actions')
    action_description = models.TextField(help_text="e.g., 'Drinking coffee angrily'")
    outfit_description = models.TextField(help_text="e.g., 'Blue Pajamas'")
    continuity_note = models.TextField(blank=True, help_text="e.g., 'Same character as c1, but changed outfit'")
    
    class Meta:
        ordering = ['scene__order']
        verbose_name = 'Action'
        verbose_name_plural = 'Actions'
    
    def __str__(self):
        return f"{self.character.name} in Scene {self.scene.order}: {self.action_description[:50]}"
