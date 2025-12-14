from django.db import models

class APIConfig(models.Model):
    vendor = models.ForeignKey("api.VendorConfig", verbose_name="Vendor", on_delete=models.CASCADE, related_name="api_configs")
    
    name = models.CharField(verbose_name="Name", max_length=255)
    endpoint = models.TextField(verbose_name="Endpoint", blank=True, null=True)
    description = models.TextField(verbose_name="Description", blank=True, null=True)
    active = models.BooleanField(verbose_name="Active", default=True)

    created_at = models.DateTimeField(verbose_name="Created at", auto_now_add=True)
    updated_at = models.DateTimeField(verbose_name="Updated at", auto_now=True)
    created_by = models.ForeignKey("accounts.User", verbose_name="Created by", on_delete=models.CASCADE, related_name="created_api_configs")
    updated_by = models.ForeignKey("accounts.User", verbose_name="Updated by", on_delete=models.CASCADE, related_name="updated_api_configs")
    
    def __str__(self):
        return f"{self.vendor.vendor} - {self.name} - {self.endpoint}"