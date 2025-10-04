from rest_framework.serializers import ModelSerializer
from .models import Post

class PostSerializer(ModelSerializer):
    class Meta:
        model = Post
        fields = ["id", "room", "title", "content", "user", "created_at"]
        read_only_fields = ["user", "created_at"]
