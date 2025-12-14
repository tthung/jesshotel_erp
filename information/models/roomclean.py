#roomclean.py

from django.db import models
from accounts.models import User
from information.models import AreaClean
from calendarapp.models import LocationPoint

class RoomClean(models.Model):
    room = models.CharField(max_length=255)
    is_active = models.BooleanField(default=False)
    location = models.ForeignKey(AreaClean, on_delete=models.SET_NULL, null=True, related_name='location_rooms')
    location_point = models.ForeignKey(LocationPoint, null=True, blank=True, on_delete=models.SET_NULL, related_name='location_poitn_rooms')
    time_clean_checkout = models.IntegerField(null=True, blank=True)
    time_clean_stay = models.IntegerField(null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_rooms')
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='updated_rooms')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.room}"
