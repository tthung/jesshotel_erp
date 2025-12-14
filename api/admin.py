
from django.contrib import admin
from api.models.vendor_config import VendorConfig, AuthType

@admin.register(VendorConfig)
class VendorConfigAdmin(admin.ModelAdmin):
    list_display = ("vendor", "auth_type", "base_url", "active", "token_updated")
    list_filter = ("active", "auth_type", "vendor")
    search_fields = ("vendor", "base_url")

    fieldsets = (
        (None, {
            "fields": ("vendor", "base_url", "auth_type", "active")
        }),
        ("Authentication", {
            "fields": (
                "api_key", "api_secret",
                "auth_url", "auth_token", "token_updated"
            ),
            "description": "Authentic configuration. Access_token will automatically update if it is OAuth2."
        }),
        ("Request Settings", {
            "fields": ("extra_headers", "extra_params")
        }),
    )

    readonly_fields = ("token_updated",)

    def get_readonly_fields(self, request, obj=None):
        # Không khóa gì cả ngoại trừ token_updated (tự sinh)
        return super().get_readonly_fields(request, obj) + ("token_updated",)