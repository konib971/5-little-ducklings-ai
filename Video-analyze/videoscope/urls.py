from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import VideoProjectViewSet, CharacterViewSet, SceneViewSet, ActionViewSet

router = DefaultRouter()
router.register(r'videos', VideoProjectViewSet, basename='video')
router.register(r'characters', CharacterViewSet, basename='character')
router.register(r'scenes', SceneViewSet, basename='scene')
router.register(r'actions', ActionViewSet, basename='action')

urlpatterns = [
    path('', include(router.urls)),
]
