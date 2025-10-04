"""
URL configuration for aideal project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from prompts.views import UserSignupView
from prompts.views import CheckUsernameView
from prompts.views import UserDetailView
from prompts.views import MeView
from community.views import session_login, session_logout
from community import views

urlpatterns = [
    path("", TemplateView.as_view(template_name="home.html"), name="home"),
    path("mypage/", TemplateView.as_view(template_name="mypage.html"), name="mypage"),
    path("admin/", admin.site.urls),
    path("api/", include("prompts.urls")),
    path("api/signup/", UserSignupView.as_view()),
    path("api/check-username/", CheckUsernameView.as_view(), name="check-username"),
    path("api/user/", UserDetailView.as_view(), name="user-detail"),
    path("api/me/", MeView.as_view(), name="me"),
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("community/", include("community.urls")),
    path("prompt/", TemplateView.as_view(template_name="prompt.html"), name="prompt"),
    path("api/session-login/", session_login, name="session-login"),
    path("api/session-logout/", session_logout, name="session-logout"),
    path("api/signup/", views.signup, name="signup"),
    
    
    
]
