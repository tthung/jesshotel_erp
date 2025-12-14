from django.db import models
from accounts.models.user import User

class Address(models.Model):
    """ Address model """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    formatted = models.CharField(max_length=255, blank=True, null=True)
    street_address = models.CharField(max_length=255, blank=True, null=True)
    locality = models.CharField( max_length=255, blank=True, null=True)
    postal_code = models.CharField( max_length=20, blank=True, null=True)
    country = models.CharField(max_length=100, blank=True, null=True)
    region = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"{self.street_address}, {self.locality}, {self.postal_code}, {self.country}"