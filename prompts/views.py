from __future__ import annotations

import json
import os
import re
from typing import List, Dict

from django.db.models import Q
from django.utils.timezone import localtime

from rest_framework import generics, permissions, serializers, status
from rest_framework.permissions import IsAdminUser, IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.serializers import ModelSerializer
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet, ReadOnlyModelViewSet

from django.contrib.auth.models import User

# ✅ OpenAI 최신 SDK
from openai import OpenAI

from .models import Category, Prompt, PromptFeedback

from .serializers import PromptFeedbackSerializer, PromptSerializer
from rest_framework.decorators import api_view, permission_classes
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from rest_framework.response import Response


# =========================
# Serializers
# =========================

class CategorySerializer(ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "description", "order"]


class PromptSerializer(ModelSerializer):
    class Meta:
        model = Prompt
        fields = ["id", "title", "content", "category", "tags", "status", "created_at"]
        read_only_fields = ["created_at"]


class UserSignupSerializer(ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "password"]
        extra_kwargs = {"password": {"write_only": True}}

    def validate_password(self, value: str) -> str:
        if not re.search(r"[A-Za-z]", value):
            raise serializers.ValidationError("비밀번호에는 영문자가 최소 1개 포함되어야 합니다.")
        if not re.search(r"\d", value):
            raise serializers.ValidationError("비밀번호에는 숫자가 최소 1개 포함되어야 합니다.")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", value):
            raise serializers.ValidationError("비밀번호에는 특수문자가 최소 1개 포함되어야 합니다.")
        if len(value) < 8:
            raise serializers.ValidationError("비밀번호는 최소 8자리 이상이어야 합니다.")
        return value

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data["username"],
            email=validated_data.get("email", ""),
            password=validated_data["password"],
        )


# =========================
# ViewSets
# =========================

class CategoryViewSet(ReadOnlyModelViewSet):
    queryset = Category.objects.order_by("order", "name")
    serializer_class = CategorySerializer


class PromptViewSet(ModelViewSet):
    queryset = Prompt.objects.all()
    serializer_class = PromptSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_permissions(self):
        if self.action in ["create", "update", "partial_update", "destroy"]:
            return [IsAdminUser()]
        return super().get_permissions()

    def get_queryset(self):
        qs = Prompt.objects.all()
        user = getattr(self.request, "user", None)
        if not (user and user.is_staff):
            qs = qs.filter(status="published")

        cat = self.request.query_params.get("category")
        if cat:
            qs = qs.filter(category_id=cat)

        q = self.request.query_params.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(title__icontains=q) |
                Q(content__icontains=q) |
                Q(tags__icontains=q)
            )

        return qs.order_by("-created_at")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def feedback(self, request, pk=None):
        prompt = self.get_object()
        feedback_type = request.data.get("feedback")

        if feedback_type not in ["like", "dislike"]:
            return Response({"error": "Invalid feedback"}, status=400)

        feedback, created = PromptFeedback.objects.update_or_create(
            prompt=prompt,
            user=request.user,
            defaults={"feedback": feedback_type}  # ✅ 수정됨
        )

        return Response({
            "message": "저장 성공",
            "feedback": feedback.feedback
        })


# =========================
# Auth / Profile
# =========================

class UserSignupView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSignupSerializer
    permission_classes = [permissions.AllowAny]

    def get(self, request, *args, **kwargs):
        username = request.query_params.get("username")
        if not username:
            return Response({"error": "username 파라미터가 필요합니다."}, status=400)

        if User.objects.filter(username=username).exists():
            return Response({"available": False, "message": "이미 존재하는 아이디"}, status=409)
        return Response({"available": True, "message": "사용 가능한 아이디"}, status=200)


class CheckUsernameView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        username = request.query_params.get("username", "").strip()
        if not username:
            return Response({"message": "username 파라미터가 필요합니다."},
                            status=status.HTTP_400_BAD_REQUEST)

        if User.objects.filter(username=username).exists():
            return Response({"available": False, "message": "이미 존재하는 아이디"},
                            status=status.HTTP_409_CONFLICT)
        return Response({"available": True, "message": "사용 가능"},
                        status=status.HTTP_200_OK)


class UserDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "date_joined": user.date_joined,
        })


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response({
            "username": user.username,
            "email": user.email,
            "date_joined": localtime(user.date_joined).strftime("%Y-%m-%d %H:%M"),
        })


# =========================
# Recommend Helpers
# =========================

def _clean_json_text(text: str) -> str:
    cleaned = re.sub(r"^```(json)?|```$", "", text, flags=re.MULTILINE).strip()
    start = cleaned.find("[")
    end = cleaned.rfind("]")
    if start != -1 and end != -1 and end >= start:
        cleaned = cleaned[start:end + 1]
    return cleaned


def _fallback_prompts(q: str) -> List[Dict[str, str]]:
    """AI 호출 실패 시에도 고퀄리티 프롬프트를 제공"""
    base = q or "작업"
    return [
        {
            "title": f"{base} — 전략적 접근 프롬프트",
            "content": (
                f"당신은 {base} 분야의 전문가입니다. "
                f"효율적이고 창의적인 {base} 전략을 제안하세요. "
                "1) 현재 상황 분석, 2) 핵심 목표 정의, 3) 단계별 실행 계획을 포함해야 합니다. "
                "실무 적용 가능성을 강조하고, 최소 3개의 구체적 예시를 제공하세요."
            ),
            "tags": f"{base}, 전략, 계획",
            "tone": "전문적",
            "length": "약 150단어",
            "purpose": "실무 전략 수립",
            "constraints": "실제 적용 가능한 예시를 반드시 포함"
        },
        {
            "title": f"{base} — 품질 검토 및 개선 프롬프트",
            "content": (
                f"아래 {base} 결과물을 검토하고 품질 개선 방안을 제안하세요. "
                "1) 명확성, 2) 일관성, 3) 효율성 기준으로 평가한 뒤, "
                "각 항목별 개선안을 표 형식으로 정리하세요. "
                "마지막으로 최우선 3가지 개선 조치를 추천하세요."
            ),
            "tags": f"{base}, 리뷰, 개선",
            "tone": "분석적",
            "length": "약 120단어",
            "purpose": "산출물 품질 향상",
            "constraints": "항목별로 반드시 구체적 개선안을 제시"
        },
        {
            "title": f"{base} — 자동화 및 워크플로우 설계 프롬프트",
            "content": (
                f"{base} 과정을 자동화하기 위한 워크플로우를 설계하세요. "
                "입력과 출력 정의, 필요한 도구, 예외 처리, 체크리스트를 포함하세요. "
                "효율성뿐 아니라 확장 가능성과 오류 최소화 방안도 다루세요."
            ),
            "tags": f"{base}, 자동화, 워크플로우",
            "tone": "실용적",
            "length": "약 130단어",
            "purpose": "업무 자동화 및 최적화",
            "constraints": "실제 구현 가능한 도구와 단계 제시"
        }
    ]


def normalize_query_with_ai(q: str) -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return q

    client = OpenAI(api_key=api_key)
    try:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": (
                    "너는 검색어 정규화 도우미야. "
                    "주어진 문장에서 핵심 키워드 구를 뽑아. "
                    "원래 의미를 축소하지 말고, 가능하면 원문 그대로 유지해. "
                    "예: '영상 편집' → '영상 편집', '블로그 글쓰기' → '블로그 글쓰기'. "
                    "절대로 지나치게 일반화하지 말라."
                )},
                {"role": "user", "content": q}
            ],
            temperature=0.0,
        )
        normalized = resp.choices[0].message.content.strip()
        
        if len(normalized) < len(q) // 2:
            return q
        
        return normalized or q
    except Exception:
        return q


def generate_ai_prompts(q: str) -> List[Dict[str, str]]:
    import os, json
    from openai import OpenAI

    api_key = os.getenv("OPENAI_API_KEY")
    use_mock = os.getenv("AIDEAL_MOCK_AI") == "1"
    model = os.getenv("AIDEAL_AI_MODEL", "gpt-4o-mini")
    temperature = float(os.getenv("AIDEAL_AI_TEMP", "0.7"))

    if use_mock or not api_key:
        return _fallback_prompts(q)

    client = OpenAI(api_key=api_key)

    system = (
        "You are a world-class prompt engineer. "
        "Your job is ONLY to design high-quality prompts for professionals. "
        "⚠️ Never answer the task yourself. Only design the prompts. "
        "Output must be a valid JSON array (exactly 3 objects). "
        "Each object must include: "
        "title, content, tags, tone, length, purpose, constraints. "
        "All text must be in Korean. "
        "The 'content' must be a long, detailed prompt (at least 100 words). "
        "Prompts must include context, objectives, audience, style, and constraints "
        "so the AI can produce professional results."
    )

    user = (
        f"주제: '{q}'\n\n"
        "업계 전문가가 실제 업무에서 바로 활용할 수 있는 고품질 프롬프트 3개를 작성하라. "
        "각 프롬프트는 다음 필드를 포함해야 한다:\n"
        "- title: 짧고 명확한 제목\n"
        "- content: AI에게 주는 상세 지시문 (최소 100단어 이상, 조건·맥락·톤 포함)\n"
        "- tags: 관련 키워드 3~5개\n"
        "- tone: 권장 톤 (예: 전문적, 경쾌한, 설득적 등)\n"
        "- length: 요구되는 출력 길이 (예: 100단어, 500자 등)\n"
        "- purpose: 사용 목적 (예: 마케팅 글, 연구 보고서, 투자 제안서 등)\n"
        "- constraints: 반드시 지켜야 할 제약조건 (예: 금지어, 문체 제한, 형식 요구 등)\n\n"
        "프롬프트는 단순 지시가 아니라, 맥락·배경·목표·대상 독자·금지 조건까지 포함해 "
        "실제 현업에서 그대로 활용할 수 있어야 한다."
    )

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user}
            ],
            temperature=temperature,
        )
        raw = resp.choices[0].message.content.strip()

        cleaned = _clean_json_text(raw)
        data = json.loads(cleaned)

        if not isinstance(data, list) or not data:
            raise ValueError("Empty or invalid JSON")

        return data
    except Exception as e:
        print(f"[AI ERROR] {e}")
        return _fallback_prompts(q)


# =========================
# Recommend View
# =========================

class RecommendView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        q_raw = request.query_params.get("q", "").strip()
        force_ai = request.query_params.get("source") == "ai"

        if not q_raw:
            return Response({"message": "검색어를 입력해주세요. (예: ?q=영상편집)"}, status=400)

        q = normalize_query_with_ai(q_raw)

        if not force_ai:
            qs = Prompt.objects.filter(
                Q(title__icontains=q) |
                Q(content__icontains=q) |
                Q(tags__icontains=q),
                status="published"
            ).order_by("-created_at")

            if qs.exists():
                data = PromptSerializer(qs, many=True, context={"request": request}).data
                return Response({
                    "source": "database",
                    "message": f"'{q}' 관련 업계 사람들이 실제 사용한 프롬프트예요.",
                    "results": data
                })
            
                cta_card = {
                    "title": "더 다양한 아이디어가 필요하신가요?",
                    "content": "AI에게 같은 주제로 새로운 프롬프트를 요청해 보세요.",
                    "tags": "AI, 제안, 추가",
                    "cta": True
                }

                return Response({
                    "source": "database",
                    "message": f"'{q}' 관련 업계 사람들이 실제 사용한 프롬프트예요.",
                    "results": list(data) + [cta_card]
                })

        data = generate_ai_prompts(q)
        use_mock = os.getenv("AIDEAL_MOCK_AI") == "1"
        api_key = os.getenv("OPENAI_API_KEY")
        is_template = use_mock or not api_key

        return Response({
            "source": "template" if is_template else "ai",
            "message": "AI가 새로운 프롬프트를 제안했어요." if force_ai else "아직 등록된 사례는 없지만, 이런 프롬프트가 도움이 될 수 있어요.",
            "results": data
        }, status=200)


# =========================
# Feedback API (함수형)
# =========================

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def feedback_prompt(request, pk):
    prompt = Prompt.objects.get(pk=pk)
    feedback_type = request.data.get("feedback")

    if feedback_type not in ["like", "dislike"]:
        return Response({"error": "Invalid feedback"}, status=400)

    feedback, created = PromptFeedback.objects.update_or_create(
        prompt=prompt, user=request.user,
        defaults={"feedback": feedback_type}  # ✅ 수정됨
    )
    return Response(PromptFeedbackSerializer(feedback).data)

