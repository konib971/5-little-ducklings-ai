from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth import get_user_model
from rest_framework.parsers import MultiPartParser, FormParser
from .models import VideoProject, Character, Scene, Action
from .serializers import (
    VideoProjectListSerializer,
    VideoProjectDetailSerializer,
    VideoProjectUploadSerializer,
    VideoProjectStatusSerializer,
    VideoProjectResultSerializer,
    CharacterSerializer,
    SceneSerializer,
    ActionSerializer,
)


class VideoProjectViewSet(viewsets.ModelViewSet):
    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        if self.request.user.is_authenticated:
            return VideoProject.objects.filter(user=self.request.user)
        # For anonymous users, return all projects or filter by a test user
        # For now, let's return all to make it visible
        return VideoProject.objects.all()

    def get_serializer_class(self):
        if self.action == 'list':
            return VideoProjectListSerializer
        elif self.action == 'upload':
            return VideoProjectUploadSerializer
        elif self.action == 'status':
            return VideoProjectStatusSerializer
        elif self.action == 'results':
            return VideoProjectResultSerializer
        return VideoProjectDetailSerializer

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=['post'], url_path='upload')
    def upload(self, request):
        serializer = VideoProjectUploadSerializer(data=request.data)
        if serializer.is_valid():
            user = request.user
            if not user.is_authenticated:
                User = get_user_model()
                user, _ = User.objects.get_or_create(username='testuser')
            
            project = serializer.save(user=user)
            
            # If video URL is provided, download the video first
            if project.video_url and not project.video_file:
                try:
                    self._download_video_from_url(project)
                except Exception as e:
                    project.status = VideoProject.Status.FAILED
                    project.save()
                    return Response(
                        {'error': f'Video indirme hatası: {str(e)}'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            # Run synchronous mock analysis (since Celery is not set up)
            self._run_mock_analysis(project)
            
            return Response(
                {'id': project.id, 'message': 'Video uploaded successfully'},
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def _download_video_from_url(self, project):
        """Download video from URL using yt-dlp."""
        import yt_dlp
        import os
        import uuid as uuid_lib
        from django.core.files import File
        from django.conf import settings
        
        # Create a unique filename
        temp_filename = f"{uuid_lib.uuid4()}"
        videos_dir = os.path.join(settings.MEDIA_ROOT, 'videos')
        os.makedirs(videos_dir, exist_ok=True)
        output_template = os.path.join(videos_dir, f"{temp_filename}.%(ext)s")
        
        ydl_opts = {
            # Simpler format selection
            'format': 'best[height<=720]/best',
            'outtmpl': output_template,
            'quiet': False,
            'no_warnings': False,
            # Restrict filenames
            'restrictfilenames': True,
            # Impersonate browser to bypass bot protection
            'impersonate': 'chrome',
            # YouTube specific options
            'extractor_args': {
                'youtube': {
                    'player_client': ['android', 'web'],
                }
            },
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(project.video_url, download=True)
                
                if info is None:
                    raise Exception("Could not extract video info")
                
                downloaded_file = ydl.prepare_filename(info)
                
                # Handle merged output (might have different extension)
                if not os.path.exists(downloaded_file):
                    # Try with .mp4 extension
                    mp4_file = os.path.join(videos_dir, f"{temp_filename}.mp4")
                    if os.path.exists(mp4_file):
                        downloaded_file = mp4_file
                    else:
                        # Find any file with the temp_filename prefix
                        for f in os.listdir(videos_dir):
                            if f.startswith(temp_filename):
                                downloaded_file = os.path.join(videos_dir, f)
                                break
                
                if not os.path.exists(downloaded_file):
                    raise Exception("Downloaded file not found")
                
                # Check file size
                file_size = os.path.getsize(downloaded_file)
                if file_size == 0:
                    os.remove(downloaded_file)
                    raise Exception("Downloaded file is empty")
                
                # Update project with the downloaded file
                relative_path = os.path.relpath(downloaded_file, settings.MEDIA_ROOT)
                project.video_file = relative_path
                
                # Use video title if project title is empty or generic
                if not project.title or project.title == 'URL Video':
                    project.title = info.get('title', 'Downloaded Video')[:255]
                
                project.save()
                
        except Exception as e:
            # Try simpler format as fallback
            ydl_opts_simple = {
                'format': 'best',
                'outtmpl': output_template,
                'quiet': False,
            }
            
            try:
                with yt_dlp.YoutubeDL(ydl_opts_simple) as ydl:
                    info = ydl.extract_info(project.video_url, download=True)
                    downloaded_file = ydl.prepare_filename(info)
                    
                    if not os.path.exists(downloaded_file) or os.path.getsize(downloaded_file) == 0:
                        raise Exception(f"Fallback download also failed: {str(e)}")
                    
                    relative_path = os.path.relpath(downloaded_file, settings.MEDIA_ROOT)
                    project.video_file = relative_path
                    
                    if not project.title or project.title == 'URL Video':
                        project.title = info.get('title', 'Downloaded Video')[:255]
                    
                    project.save()
            except Exception as fallback_error:
                # Final fallback: try direct download for direct video URLs
                try:
                    self._direct_download(project, temp_filename, videos_dir, settings)
                except Exception as direct_error:
                    raise Exception(f"Video indirme başarısız: {str(direct_error)}")
    
    def _direct_download(self, project, temp_filename, videos_dir, settings):
        """Direct download for .mp4 and other direct video URLs."""
        import requests
        import os
        
        url = project.video_url
        
        # Check if URL ends with video extension
        video_extensions = ['.mp4', '.webm', '.mov', '.avi', '.mkv']
        ext = '.mp4'  # default
        for ve in video_extensions:
            if ve in url.lower():
                ext = ve
                break
        
        output_file = os.path.join(videos_dir, f"{temp_filename}{ext}")
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }
        
        response = requests.get(url, headers=headers, stream=True, timeout=60)
        response.raise_for_status()
        
        with open(output_file, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        if os.path.getsize(output_file) == 0:
            os.remove(output_file)
            raise Exception("Direct download resulted in empty file")
        
        relative_path = os.path.relpath(output_file, settings.MEDIA_ROOT)
        project.video_file = relative_path
        project.save()
    
    def _run_mock_analysis(self, project):
        """Run video analysis using Gemini AI."""
        import os
        import json
        import google.generativeai as genai
        
        # Set the API key
        api_key = 'AIzaSyBt8MYotae3ZKVMJCvumIZxAhxg27kYAXo'
        genai.configure(api_key=api_key)
        
        # Update status to processing
        project.status = VideoProject.Status.PROCESSING
        project.save()
        
        try:
            # Upload video to Gemini
            video_path = project.video_file.path
            video_file = genai.upload_file(video_path)
            
            # Wait for file to be ready
            import time
            while video_file.state.name == 'PROCESSING':
                time.sleep(2)
                video_file = genai.get_file(video_file.name)
            
            if video_file.state.name == 'FAILED':
                raise Exception('Video processing failed')
            
            # Analyze with Gemini 2.5 Pro
            model = genai.GenerativeModel('models/gemini-2.5-pro')
            
            system_prompt = """You are an expert Video Analyst and Film Critic. Analyze this video in EXTREME DETAIL and extract comprehensive structured data.

**CRITICAL CHARACTER IDENTIFICATION RULES:**
1. **MIRROR REFLECTIONS ARE NOT SEPARATE CHARACTERS!** If a person is looking at themselves in a mirror, their reflection is the SAME character, not a new one.
2. **SHADOWS, SILHOUETTES, PHOTOS, POSTERS of a person are NOT separate characters.**
3. **Same person from different angles or in different shots = SAME character_id**
4. Focus on facial features, body structure, voice, and context to identify the same person across the video.
5. When in doubt, assume it's the same person rather than creating a new character.

**CONTENT REQUIREMENTS:**
1. Each scene summary MUST be at least 150 words with rich details about:
   - SET/DECOR: Describe the environment, furniture, colors, decorations, props visible
   - LIGHTING: Natural/artificial, mood, time of day suggested
   - ATMOSPHERE: Overall mood, feeling, ambiance of the scene
   - CHARACTER ACTIONS: What each character does in detail, their movements, gestures
   - CHARACTER EMOTIONS: Facial expressions, body language, emotional state
   - INTERACTIONS: How characters interact with each other and the environment
   - CAMERA: Any notable camera movements, angles, or shots

2. Character descriptions must be detailed (50+ words each):
   - Physical appearance (height, build, hair color/style, skin tone)
   - Clothing details (colors, style, accessories)
   - Distinguishing features

3. IMPORTANT: Same character = same character_id even if outfit changes or seen from different angle/reflection

**JSON Structure:**
{
  "video_overview": "A 200+ word comprehensive overview of the entire video content",
  "characters": [
    {
      "id": "c1", 
      "name": "Descriptive Name",
      "visual_traits": "Detailed 50+ word description of physical appearance",
      "personality_notes": "Observed personality traits based on behavior"
    }
  ],
  "scenes": [
    {
      "start": "00:00", 
      "end": "00:15", 
      "location": "Detailed location description",
      "decor_description": "50+ word description of the set, props, and environment",
      "lighting_mood": "Description of lighting and atmosphere",
      "summary": "150+ word detailed summary of everything happening in this scene",
      "events": [
        {
          "character_id": "c1",
          "action": "Detailed description of what the character does",
          "emotion": "Character's emotional state",
          "outfit": "Detailed clothing description",
          "is_outfit_change": false
        }
      ]
    }
  ]
}

Return ONLY valid JSON, no markdown formatting."""
            
            response = model.generate_content(
                [video_file, system_prompt],
                generation_config=genai.GenerationConfig(
                    response_mime_type="application/json"
                )
            )
            
            # Parse response
            result = json.loads(response.text)
            
            # Save raw response
            project.ai_raw_response = result
            project.save()
            
            # Create characters
            character_map = {}
            for char_data in result.get('characters', []):
                char = Character.objects.create(
                    project=project,
                    internal_id=char_data.get('id', ''),
                    name=char_data.get('name', 'Unknown'),
                    description=char_data.get('visual_traits', '')
                )
                character_map[char_data.get('id', '')] = char
            
            # Create scenes and actions
            for order, scene_data in enumerate(result.get('scenes', []), start=1):
                scene = Scene.objects.create(
                    project=project,
                    order=order,
                    start_time=scene_data.get('start', ''),
                    end_time=scene_data.get('end', ''),
                    location=scene_data.get('location', ''),
                    summary=scene_data.get('summary', ''),
                    decor_description=scene_data.get('decor_description', ''),
                    lighting_mood=scene_data.get('lighting_mood', '')
                )
                
                for event in scene_data.get('events', []):
                    char_id = event.get('character_id', '')
                    character = character_map.get(char_id)
                    if character:
                        emotion = event.get('emotion', '')
                        continuity_note = event.get('continuity_note', '')
                        if event.get('is_outfit_change'):
                            continuity_note = 'Outfit change'
                        
                        Action.objects.create(
                            scene=scene,
                            character=character,
                            action_description=event.get('action', ''),
                            outfit_description=event.get('outfit', ''),
                            continuity_note=continuity_note
                        )
            
            # Cleanup uploaded file
            try:
                genai.delete_file(video_file.name)
            except:
                pass
            
            # Mark as completed
            project.status = VideoProject.Status.COMPLETED
            project.save()
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            project.status = VideoProject.Status.FAILED
            project.save()
            raise e



    @action(detail=True, methods=['get'], url_path='status')
    def status(self, request, pk=None):
        project = self.get_object()
        serializer = VideoProjectStatusSerializer(project)
        return Response(serializer.data)

    @action(detail=True, methods=['get'], url_path='results')
    def results(self, request, pk=None):
        project = self.get_object()
        if project.status != VideoProject.Status.COMPLETED:
            return Response(
                {'error': 'Video processing not completed yet'},
                status=status.HTTP_400_BAD_REQUEST
            )
        serializer = VideoProjectResultSerializer(project)
        return Response(serializer.data)

    @action(detail=True, methods=['get'], url_path='video')
    def video(self, request, pk=None):
        """Serve video file for playback."""
        from django.http import FileResponse
        project = self.get_object()
        if project.video_file:
            return FileResponse(
                open(project.video_file.path, 'rb'),
                content_type='video/mp4'
            )
        return Response(
            {'error': 'Video file not found'},
            status=status.HTTP_404_NOT_FOUND
        )


class CharacterViewSet(viewsets.ModelViewSet):
    serializer_class = CharacterSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Character.objects.filter(project__user=self.request.user)


class SceneViewSet(viewsets.ModelViewSet):
    serializer_class = SceneSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Scene.objects.filter(project__user=self.request.user)


class ActionViewSet(viewsets.ModelViewSet):
    serializer_class = ActionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Action.objects.filter(scene__project__user=self.request.user)
