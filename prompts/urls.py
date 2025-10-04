from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import PromptViewSet, CategoryViewSet, RecommendView

router = DefaultRouter()
router.register(r'prompts', PromptViewSet, basename='prompt')
router.register(r'categories', CategoryViewSet, basename='category')

urlpatterns = [
    *router.urls,
    path('recommend/', RecommendView.as_view(), name="recommend"),
]

 


