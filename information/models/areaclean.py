#areaclean.py

from django.db import models
from accounts.models import User
from calendarapp.models import LocationPoint

class AreaClean(models.Model):
    name = models.CharField(max_length=255, unique=True)
    address = models.TextField(blank=True, null=True)
    location_point = models.ForeignKey(LocationPoint, null=True, blank=True, on_delete=models.SET_NULL, related_name='areaclean')
    is_active = models.BooleanField(default=False)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_areas')
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='updated_areas')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name