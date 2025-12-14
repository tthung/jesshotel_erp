from django.db import models
from accounts.models.user import User

class EmailAlias(models.Model):
    """ Email Alias model """
    alias = models.EmailField(max_length=255, unique=True, null=True, blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="email_aliases")

    def __str__(self):
        return self.alias