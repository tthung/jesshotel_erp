from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils.timezone import now

class AuthType(models.TextChoices):
    NONE = 'none', _('None')
    BEARER = 'bearer', _('Bearer Token')
    BASIC = 'basic', _('Basic Auth')
    APIKEY = 'apikey', _('API Key')

class VendorConfig(models.Model):
    vendor = models.CharField(max_length=50, unique=True)
    base_url = models.URLField()

    api_key = models.CharField(max_length=255, blank=True, null=True)
    api_secret = models.CharField(max_length=255, blank=True, null=True)

    auth_type = models.CharField(max_length=20, choices=AuthType.choices, default=AuthType.NONE)
    auth_url = models.URLField(blank=True, null=True)

    auth_token = models.CharField(max_length=2048, blank=True, null=True)
    token_updated = models.DateTimeField(blank=True, null=True)

    extra_headers = models.JSONField(default=dict, blank=True)
    extra_params = models.JSONField(default=dict, blank=True)

    active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.vendor} ({self.auth_type})"