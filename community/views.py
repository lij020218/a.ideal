from django.shortcuts import render , get_object_or_404 ,redirect
from django.contrib import messages
from rest_framework import viewsets, permissions
from .models import Post, Comment
from .serializers import PostSerializer
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.contrib.auth import logout as django_logout
from django.contrib.auth.models import User
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth import authenticate, login
from django.views.decorators.csrf import csrf_exempt
import json

class PostViewSet(viewsets.ModelViewSet):
    queryset = Post.objects.all().order_by("-created_at")
    serializer_class = PostSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        room = self.request.query_params.get("room")
        qs = Post.objects.all()
        if room:
            qs = qs.filter(room=room)
        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    


def community_home(request):
    return render(request, "community_home.html")

def post_detail(request, pk):
    post = get_object_or_404(Post, pk=pk)
    return render(request, "community_post_detail.html", {"post": post})

def room_view(request, room):
    posts = Post.objects.filter(room=room).order_by("-created_at")
    room_name = dict(Post.ROOM_CHOICES).get(room, "커뮤니티")
    return render(request, "community_room.html", {
        "posts": posts,
        "room": room,
        "room_name": room_name
    })

@login_required
def add_comment(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if request.method == "POST":
        if not request.user.is_authenticated:
            return HttpResponseForbidden("로그인 후 댓글 작성 가능합니다.")  # ✅ 강제 차단
        
        content = request.POST.get("content")
        parent_id = request.POST.get("parent_id")  # ✅ 답글 여부 확인
        if content.strip():
            parent = None
            if parent_id:  # ✅ parent_id가 있으면 대댓글
                parent = Comment.objects.filter(id=parent_id, post=post).first()
            Comment.objects.create(
                post=post,
                user=request.user,
                content=content,
                parent=parent
            )
    return redirect("community-post-detail", pk=post.pk)


@login_required
def delete_comment(request, pk):
    comment = get_object_or_404(Comment, pk=pk)

    # 권한 체크 (작성자만 가능)
    if comment.user != request.user:
        return HttpResponseForbidden("본인 댓글만 삭제할 수 있습니다.")

    if request.method == "POST":
        post_id = comment.post.pk
        comment.delete()
        return redirect("community-post-detail", pk=post_id)


@login_required
def new_post(request, room):
    # 방 이름 → 한국어로 매핑
    room_names = {
        "editors": "편집자들의 방",
        "designers": "디자이너들의 방",
        "founders": "창업가들의 방",
    }
    room_label = room_names.get(room, "알 수 없는 방")

    if request.method == "POST":
        title = request.POST.get("title")
        content = request.POST.get("content")
        if title and content:
            Post.objects.create(
                user=request.user,
                room=room,
                title=title,
                content=content
            )
            return redirect("community-room", room=room)  # 방 목록으로 돌아가기
    return render(request, "community_new_post.html", {"room": room, "room_label": room_label})

@login_required
def delete_post(request, pk):
    post = get_object_or_404(Post, pk=pk)

    if post.user != request.user:
        return HttpResponseForbidden("본인 게시글만 삭제할 수 있습니다.")

    if request.method == "POST":
        room = post.room
        post.delete()
        return redirect("community-room", room=room)
    

@csrf_exempt
@api_view(["POST"])
@permission_classes([AllowAny])  # 로그인은 누구나 가능해야 함
def session_login(request):
    try:
        data = json.loads(request.body.decode())
        username = data.get("username")
        password = data.get("password")

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)  # ✅ Django 세션 로그인 처리
            return JsonResponse({"ok": True})
        return JsonResponse({"ok": False, "error": "아이디 또는 비밀번호 오류"}, status=400)
    except Exception as e:
        return JsonResponse({"ok": False, "error": str(e)}, status=500)


@csrf_exempt
@api_view(["POST"])
@permission_classes([AllowAny])
def session_logout(request):
    django_logout(request)
    return JsonResponse({"ok": True})

@csrf_exempt   # ✅ 추가
def signup(request):
    if request.method != "POST":
        return JsonResponse({"ok": False, "message": "POST 요청만 허용됩니다."}, status=405)

    data = json.loads(request.body.decode("utf-8"))
    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    if not username or not password:
        return JsonResponse({"ok": False, "message": "아이디와 비밀번호는 필수입니다."}, status=400)

    if User.objects.filter(username=username).exists():
        return JsonResponse({"ok": False, "message": "이미 존재하는 아이디입니다."}, status=400)

    User.objects.create_user(username=username, email=email, password=password)
    return JsonResponse({"ok": True, "message": "회원가입 성공"})




# Create your views here.
