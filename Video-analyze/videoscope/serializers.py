from rest_framework import serializers
from .models import VideoProject, Character, Scene, Action


class ActionSerializer(serializers.ModelSerializer):
    character_internal_id = serializers.CharField(source='character.internal_id', read_only=True)
    character_name = serializers.CharField(source='character.name', read_only=True)

    class Meta:
        model = Action
        fields = [
            'id',
            'scene',
            'character',
            'character_internal_id',
            'character_name',
            'action_description',
            'outfit_description',
            'continuity_note',
        ]
        read_only_fields = ['id']


class CharacterSerializer(serializers.ModelSerializer):
    actions = ActionSerializer(many=True, read_only=True)

    class Meta:
        model = Character
        fields = [
            'id',
            'project',
            'internal_id',
            'name',
            'description',
            'actions',
        ]
        read_only_fields = ['id']


class SceneSerializer(serializers.ModelSerializer):
    actions = ActionSerializer(many=True, read_only=True)

    class Meta:
        model = Scene
        fields = [
            'id',
            'project',
            'order',
            'start_time',
            'end_time',
            'location',
            'summary',
            'decor_description',
            'lighting_mood',
            'actions',
        ]
        read_only_fields = ['id']


class VideoProjectListSerializer(serializers.ModelSerializer):
    class Meta:
        model = VideoProject
        fields = [
            'id',
            'title',
            'status',
            'upload_date',
            'duration_seconds',
        ]
        read_only_fields = ['id', 'status', 'upload_date', 'duration_seconds']


class VideoProjectDetailSerializer(serializers.ModelSerializer):
    characters = CharacterSerializer(many=True, read_only=True)
    scenes = SceneSerializer(many=True, read_only=True)

    class Meta:
        model = VideoProject
        fields = [
            'id',
            'user',
            'video_file',
            'title',
            'status',
            'upload_date',
            'duration_seconds',
            'ai_raw_response',
            'characters',
            'scenes',
        ]
        read_only_fields = ['id', 'user', 'status', 'upload_date', 'duration_seconds', 'ai_raw_response']


class VideoProjectUploadSerializer(serializers.ModelSerializer):
    video_file = serializers.FileField(required=False, allow_null=True)
    video_url = serializers.URLField(required=False, allow_blank=True, max_length=2000)
    
    class Meta:
        model = VideoProject
        fields = ['id', 'video_file', 'video_url', 'title']
        read_only_fields = ['id']
    
    def validate(self, attrs):
        video_file = attrs.get('video_file')
        video_url = attrs.get('video_url')
        
        if not video_file and not video_url:
            raise serializers.ValidationError(
                "Video dosyası veya video URL'si gereklidir."
            )
        
        return attrs


class VideoProjectStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = VideoProject
        fields = ['id', 'status']
        read_only_fields = ['id', 'status']


class VideoProjectResultSerializer(serializers.ModelSerializer):
    characters = CharacterSerializer(many=True, read_only=True)
    scenes = SceneSerializer(many=True, read_only=True)
    video_overview = serializers.SerializerMethodField()

    class Meta:
        model = VideoProject
        fields = [
            'id',
            'title',
            'status',
            'duration_seconds',
            'video_overview',
            'characters',
            'scenes',
        ]
    
    def get_video_overview(self, obj):
        if obj.ai_raw_response and isinstance(obj.ai_raw_response, dict):
            return obj.ai_raw_response.get('video_overview', '')
        return ''
