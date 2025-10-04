from django.db import models
from django.contrib.auth.models import User

class Post(models.Model):
    ROOM_CHOICES = [
        ("editors", "편집자들의 방"),
        ("designers", "디자이너들의 방"),
        ("founders", "창업가들의 방"),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    room = models.CharField(max_length=20, choices=ROOM_CHOICES)
    title = models.CharField(max_length=200)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.room})"
    
class Comment(models.Model):
    post = models.ForeignKey(Post, related_name="comments", on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="replies")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.content[:20]}"


# Create your models here.
