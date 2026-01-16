"""
VideoScope AI Service - Gemini 1.5 Pro Integration

This module provides services for video analysis using Google Gemini 1.5 Pro.
It handles video upload, AI processing, and response parsing.
"""

import os
import json
import time
import logging
from typing import Dict, Any, Optional
from dotenv import load_dotenv

import google.generativeai as genai

# Load environment variables
load_dotenv()

# Configure logging
logger = logging.getLogger(__name__)


class GeminiAPIError(Exception):
    """Custom exception for Gemini API errors."""
    
    def __init__(self, message: str, original_error: Optional[Exception] = None):
        self.message = message
        self.original_error = original_error
        super().__init__(self.message)


class GeminiVideoService:
    """
    Service class for interacting with Google Gemini 1.5 Pro API.
    Handles video upload, processing, and analysis.
    """
    
    # System prompt as defined in PRD.md
    SYSTEM_PROMPT = """You are an expert Video Continuity Analyst. Your job is to analyze this video file and extract structured data about scenes and characters.

**CRITICAL INSTRUCTIONS FOR CHARACTER CONTINUITY:**
1.  **Identity over Outfit:** Focus on facial features, hair, build, and context to identify characters.
2.  **Re-ID Challenge:** If a character appears in Scene 1 wearing a Suit, and in Scene 3 wearing Pajamas, you MUST identify them as the SAME `character_id`. Do not create a new character just because the clothes changed.
3.  **Output Format:** You must return valid JSON only. No markdown formatting, no preamble.

**JSON Structure:**
{
  "characters": [
    {"id": "c1", "name": "The Detective", "visual_traits": "..."}
  ],
  "scenes": [
    {
      "start": "00:00", "end": "00:15", "location": "...",
      "events": [
        {
          "character_id": "c1",
          "action": "...",
          "outfit": "Trench coat",
          "is_outfit_change": false
        }
      ]
    }
  ]
}"""
    
    def __init__(self):
        """Initialize the Gemini service with API key from environment."""
        self.api_key = os.getenv('GOOGLE_API_KEY')
        if not self.api_key:
            raise GeminiAPIError(
                "GOOGLE_API_KEY not found in environment variables. "
                "Please add it to your .env file."
            )
        
        # Configure the Gemini API
        genai.configure(api_key=self.api_key)
        
        # Initialize the model
        self.model = genai.GenerativeModel('gemini-1.5-pro')
    
    def upload_video_to_gemini(self, file_path: str) -> Any:
        """
        Upload a video file to Google AI File API.
        
        Args:
            file_path: Path to the video file.
            
        Returns:
            The uploaded file object from Gemini.
            
        Raises:
            GeminiAPIError: If upload fails.
        """
        try:
            logger.info(f"Uploading video to Gemini: {file_path}")
            
            if not os.path.exists(file_path):
                raise GeminiAPIError(f"Video file not found: {file_path}")
            
            # Upload the file
            video_file = genai.upload_file(file_path)
            logger.info(f"Video uploaded successfully. File name: {video_file.name}")
            
            return video_file
            
        except Exception as e:
            logger.error(f"Failed to upload video: {str(e)}")
            raise GeminiAPIError(f"Video upload failed: {str(e)}", e)
    
    def wait_for_file_active(self, file: Any, timeout: int = 300, poll_interval: int = 10) -> bool:
        """
        Wait for the uploaded file to become ACTIVE.
        
        Args:
            file: The file object returned from upload_video_to_gemini.
            timeout: Maximum time to wait in seconds (default: 5 minutes).
            poll_interval: Time between status checks in seconds.
            
        Returns:
            True if file became active, False if timeout.
            
        Raises:
            GeminiAPIError: If file processing fails.
        """
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            # Get current file status
            file_info = genai.get_file(file.name)
            
            logger.info(f"File status: {file_info.state.name}")
            
            if file_info.state.name == 'ACTIVE':
                logger.info("File is ready for processing")
                return True
            elif file_info.state.name == 'FAILED':
                raise GeminiAPIError(f"File processing failed: {file.name}")
            
            # Wait before next check
            time.sleep(poll_interval)
        
        logger.warning(f"Timeout waiting for file to become active: {file.name}")
        return False
    
    def analyze_video(self, video_file: Any) -> Dict[str, Any]:
        """
        Send the video to Gemini 1.5 Pro for analysis.
        
        Args:
            video_file: The uploaded video file object.
            
        Returns:
            Parsed JSON response from Gemini.
            
        Raises:
            GeminiAPIError: If analysis fails or response is invalid.
        """
        try:
            logger.info("Sending video to Gemini for analysis...")
            
            # Create the prompt with video
            response = self.model.generate_content(
                [video_file, self.SYSTEM_PROMPT],
                generation_config=genai.GenerationConfig(
                    response_mime_type="application/json"
                )
            )
            
            # Get the response text
            response_text = response.text
            logger.info(f"Received response from Gemini (length: {len(response_text)} chars)")
            
            # Parse JSON response
            try:
                result = json.loads(response_text)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse Gemini response as JSON: {response_text[:500]}")
                raise GeminiAPIError(f"Invalid JSON response from Gemini: {str(e)}", e)
            
            # Validate response structure
            self._validate_response_structure(result)
            
            return result
            
        except Exception as e:
            if isinstance(e, GeminiAPIError):
                raise
            logger.error(f"Video analysis failed: {str(e)}")
            raise GeminiAPIError(f"Video analysis failed: {str(e)}", e)
    
    def _validate_response_structure(self, response: Dict[str, Any]) -> None:
        """
        Validate that the response has the expected structure.
        
        Args:
            response: The parsed JSON response.
            
        Raises:
            GeminiAPIError: If structure is invalid.
        """
        if 'characters' not in response:
            raise GeminiAPIError("Response missing 'characters' field")
        
        if 'scenes' not in response:
            raise GeminiAPIError("Response missing 'scenes' field")
        
        if not isinstance(response['characters'], list):
            raise GeminiAPIError("'characters' must be a list")
        
        if not isinstance(response['scenes'], list):
            raise GeminiAPIError("'scenes' must be a list")
        
        # Validate character structure
        for char in response['characters']:
            if 'id' not in char:
                raise GeminiAPIError("Character missing 'id' field")
        
        # Validate scene structure
        for scene in response['scenes']:
            if 'start' not in scene or 'end' not in scene:
                raise GeminiAPIError("Scene missing 'start' or 'end' field")
            if 'events' not in scene:
                raise GeminiAPIError("Scene missing 'events' field")
    
    def cleanup_file(self, file: Any) -> None:
        """
        Delete the uploaded file from Gemini.
        
        Args:
            file: The file object to delete.
        """
        try:
            genai.delete_file(file.name)
            logger.info(f"Deleted file from Gemini: {file.name}")
        except Exception as e:
            logger.warning(f"Failed to delete file {file.name}: {str(e)}")


class GeminiResponseParser:
    """
    Parser for Gemini AI responses.
    Saves parsed data to database models.
    """
    
    def __init__(self):
        """Initialize the parser."""
        pass
    
    def parse_and_save(self, project, response_json: Dict[str, Any]) -> Dict[str, int]:
        """
        Parse the Gemini response and save to database.
        
        Args:
            project: VideoProject model instance.
            response_json: The parsed JSON from Gemini.
            
        Returns:
            Dictionary with counts of created objects.
        """
        # Import models here to avoid circular imports
        from .models import Character, Scene, Action
        
        logger.info(f"Parsing response for project: {project.id}")
        
        # Store raw response for backup
        project.ai_raw_response = response_json
        project.save(update_fields=['ai_raw_response'])
        
        # Create characters first
        character_map = self._create_characters(project, response_json.get('characters', []))
        
        # Create scenes and actions
        scene_count, action_count = self._create_scenes(
            project, 
            response_json.get('scenes', []), 
            character_map
        )
        
        result = {
            'characters': len(character_map),
            'scenes': scene_count,
            'actions': action_count
        }
        
        logger.info(f"Parsing complete: {result}")
        return result
    
    def _create_characters(self, project, characters_data: list) -> Dict[str, Any]:
        """
        Create Character objects from parsed data.
        
        Args:
            project: VideoProject instance.
            characters_data: List of character dictionaries from Gemini.
            
        Returns:
            Dictionary mapping character IDs to Character model instances.
        """
        from .models import Character
        
        character_map = {}
        
        for char_data in characters_data:
            char_id = char_data.get('id', '')
            
            character = Character.objects.create(
                project=project,
                internal_id=char_id,
                name=char_data.get('name', 'Unknown Character'),
                description=char_data.get('visual_traits', '')
            )
            
            character_map[char_id] = character
            logger.debug(f"Created character: {character.name} (ID: {char_id})")
        
        return character_map
    
    def _create_scenes(
        self, 
        project, 
        scenes_data: list, 
        character_map: Dict[str, Any]
    ) -> tuple:
        """
        Create Scene and Action objects from parsed data.
        
        Args:
            project: VideoProject instance.
            scenes_data: List of scene dictionaries from Gemini.
            character_map: Dictionary mapping character IDs to Character instances.
            
        Returns:
            Tuple of (scene_count, action_count).
        """
        from .models import Scene, Action
        
        scene_count = 0
        action_count = 0
        
        for order, scene_data in enumerate(scenes_data, start=1):
            # Create scene
            scene = Scene.objects.create(
                project=project,
                order=order,
                start_time=scene_data.get('start', ''),
                end_time=scene_data.get('end', ''),
                location=scene_data.get('location', 'Unknown Location'),
                summary=scene_data.get('summary', '')
            )
            scene_count += 1
            logger.debug(f"Created scene {order}: {scene.location}")
            
            # Create actions for this scene
            for event_data in scene_data.get('events', []):
                char_id = event_data.get('character_id', '')
                character = character_map.get(char_id)
                
                if not character:
                    logger.warning(f"Character {char_id} not found for event in scene {order}")
                    continue
                
                # Build continuity note if outfit changed
                is_outfit_change = event_data.get('is_outfit_change', False)
                continuity_note = ""
                if is_outfit_change:
                    continuity_note = f"Same character as {char_id}, but changed outfit"
                
                Action.objects.create(
                    scene=scene,
                    character=character,
                    action_description=event_data.get('action', ''),
                    outfit_description=event_data.get('outfit', ''),
                    continuity_note=continuity_note
                )
                action_count += 1
        
        return scene_count, action_count


def analyze_video_pipeline(project) -> Dict[str, Any]:
    """
    Complete video analysis pipeline.
    
    This is a convenience function that runs the entire analysis process:
    1. Upload video to Gemini
    2. Wait for processing
    3. Analyze video
    4. Parse and save results
    
    Args:
        project: VideoProject model instance.
        
    Returns:
        Dictionary with analysis results.
        
    Raises:
        GeminiAPIError: If any step fails.
    """
    service = GeminiVideoService()
    parser = GeminiResponseParser()
    
    video_file = None
    
    try:
        # Step 1: Upload video
        video_file = service.upload_video_to_gemini(project.video_file.path)
        
        # Step 2: Wait for file to be ready
        if not service.wait_for_file_active(video_file):
            raise GeminiAPIError("Timeout waiting for video to be processed")
        
        # Step 3: Analyze video
        response = service.analyze_video(video_file)
        
        # Step 4: Parse and save results
        result = parser.parse_and_save(project, response)
        
        return result
        
    finally:
        # Cleanup: Delete file from Gemini
        if video_file:
            service.cleanup_file(video_file)
