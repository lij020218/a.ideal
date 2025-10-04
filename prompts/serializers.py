from rest_framework import serializers
from .models import Prompt, PromptFeedback


class PromptSerializer(serializers.ModelSerializer):
    user_feedback = serializers.SerializerMethodField()

    class Meta:
        model = Prompt
        fields = ["id", "title", "content", "category", "tags", "status", "created_at", "user_feedback"]
        read_only_fields = ["created_at"]

    def get_user_feedback(self, obj):
        user = self.context.get("request").user
        if user.is_authenticated:
            feedback = obj.feedbacks.filter(user=user).first()
            if feedback:
                return feedback.feedback  # "like" or "dislike"
        return None


class PromptFeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = PromptFeedback
        fields = ["id", "prompt", "user", "feedback", "created_at"]
        read_only_fields = ["user", "created_at"]

    def create(self, validated_data):
        """user는 request에서 자동 주입"""
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            validated_data["user"] = request.user
        return super().create(validated_data)

