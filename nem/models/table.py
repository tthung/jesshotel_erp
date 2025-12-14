from django.db import models
from accounts.models import User
from api.models import DotykackaTable

class Table(models.Model):
    name = models.CharField(max_length=50)
    restaurant = models.ForeignKey("nem.Restaurant", on_delete=models.CASCADE, null=True, blank=True, related_name="restaurant_table")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="created_by_table")
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_by_table")
    
    dotykacka_table = models.ForeignKey(DotykackaTable, on_delete=models.CASCADE, null=True, blank=True, related_name="doytkacka_table")

    def __str__(self):
        return self.name