from django.db import models
from .user import User
from django.utils.timezone import now, timedelta

class UserToken(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='token')
    access_token = models.TextField()
    refresh_token = models.TextField(null=True, blank=True)
    expires_at = models.DateTimeField()

    def is_expired(self):
        """Kiểm tra token đã hết hạn hay chưa."""
        return now() >= self.expires_at

    def __str__(self):
        return f"Token for {self.user.username}"

    class Meta:
        app_label = 'accounts'