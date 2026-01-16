"""
VideoScope Celery Tasks - Asynchronous Video Processing

This module contains Celery tasks for video analysis.
Tasks are triggered when a video is uploaded and handle the entire
AI processing pipeline asynchronously.
"""

import logging
from celery import shared_task
from celery.exceptions import MaxRetriesExceededError

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,  # Wait 60 seconds before retry
    autoretry_for=(Exception,),
    retry_backoff=True,  # Exponential backoff
    retry_backoff_max=600,  # Max 10 minutes between retries
    retry_jitter=True  # Add randomness to prevent thundering herd
)
def analyze_video_task(self, project_id: str) -> dict:
    """
    Celery task to analyze a video using Gemini AI.
    
    This task is triggered when a video is uploaded. It:
    1. Updates project status to PROCESSING
    2. Uploads video to Gemini File API
    3. Waits for video to be ready
    4. Sends to Gemini 1.5 Pro for analysis
    5. Parses response and saves to database
    6. Updates project status to COMPLETED or FAILED
    
    Args:
        project_id: UUID of the VideoProject to analyze.
        
    Returns:
        Dictionary with analysis results.
        
    Raises:
        Exception: If analysis fails after all retries.
    """
    from .models import VideoProject
    from .services import analyze_video_pipeline, GeminiAPIError
    
    logger.info(f"Starting video analysis for project: {project_id}")
    
    try:
        # Get the project
        project = VideoProject.objects.get(id=project_id)
    except VideoProject.DoesNotExist:
        logger.error(f"Project not found: {project_id}")
        return {'status': 'error', 'message': 'Project not found'}
    
    # Update status to PROCESSING
    project.status = 'PROCESSING'
    project.save(update_fields=['status'])
    
    try:
        # Run the analysis pipeline
        result = analyze_video_pipeline(project)
        
        # Update status to COMPLETED
        project.status = 'COMPLETED'
        project.save(update_fields=['status'])
        
        logger.info(f"Video analysis completed for project: {project_id}")
        logger.info(f"Results: {result}")
        
        return {
            'status': 'success',
            'project_id': str(project_id),
            'results': result
        }
        
    except GeminiAPIError as e:
        logger.error(f"Gemini API error for project {project_id}: {str(e)}")
        
        # Check if we should retry
        if self.request.retries < self.max_retries:
            logger.info(f"Retrying task (attempt {self.request.retries + 1}/{self.max_retries})")
            # Let Celery handle the retry with autoretry_for
            raise
        
        # Max retries exceeded - mark as failed
        project.status = 'FAILED'
        project.save(update_fields=['status'])
        
        return {
            'status': 'error',
            'project_id': str(project_id),
            'message': str(e)
        }
        
    except Exception as e:
        logger.exception(f"Unexpected error analyzing project {project_id}: {str(e)}")
        
        # Mark as failed for unexpected errors
        project.status = 'FAILED'
        project.save(update_fields=['status'])
        
        return {
            'status': 'error',
            'project_id': str(project_id),
            'message': f'Unexpected error: {str(e)}'
        }


@shared_task
def cleanup_failed_projects():
    """
    Periodic task to cleanup stuck projects.
    
    Projects that have been in PROCESSING status for too long
    are marked as FAILED.
    """
    from datetime import timedelta
    from django.utils import timezone
    from .models import VideoProject
    
    # Find projects stuck in PROCESSING for more than 30 minutes
    timeout_threshold = timezone.now() - timedelta(minutes=30)
    
    stuck_projects = VideoProject.objects.filter(
        status='PROCESSING',
        upload_date__lt=timeout_threshold
    )
    
    count = stuck_projects.count()
    
    if count > 0:
        stuck_projects.update(status='FAILED')
        logger.warning(f"Marked {count} stuck projects as FAILED")
    
    return {'cleaned_up': count}


# Django signals to trigger task on video upload
def setup_signals():
    """
    Setup Django signals to trigger video analysis.
    
    This should be called from the app's ready() method in apps.py.
    """
    from django.db.models.signals import post_save
    from django.dispatch import receiver
    from .models import VideoProject
    
    @receiver(post_save, sender=VideoProject)
    def trigger_video_analysis(sender, instance, created, **kwargs):
        """
        Signal handler to trigger analysis when a new video is uploaded.
        
        Only triggers for newly created projects with PENDING status.
        """
        if created and instance.status == 'PENDING':
            logger.info(f"New video uploaded, queuing analysis: {instance.id}")
            
            # Delay the task slightly to ensure transaction is committed
            analyze_video_task.apply_async(
                args=[str(instance.id)],
                countdown=2  # Wait 2 seconds before starting
            )
