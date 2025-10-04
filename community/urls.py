# community/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import PostViewSet
from .views import community_home , room_view , post_detail , add_comment , delete_comment , new_post, delete_post
from . import views

router = DefaultRouter()
router.register(r'posts', PostViewSet)

urlpatterns = [
    
    path('', community_home, name="community_home"),
    path("<str:room>/", room_view, name="community-room"),
    path("<str:room>/new/", new_post, name="community-new-post"),
    path("post/<int:pk>/", post_detail, name="community-post-detail"),
    path("api/signup/", views.signup, name="signup"),
    path("post/<int:pk>/comment/", add_comment, name="add_comment"),
    path("comment/<int:pk>/delete/", delete_comment, name="community-comment-delete"),
    path("post/<int:pk>/delete/", delete_post, name="delete_post"),
    path('', include(router.urls)),
    path("api/session-login/", views.session_login, name="session-login"),     # 추가
    path("api/session-logout/", views.session_logout, name="session-logout"), # 추가
    
]

