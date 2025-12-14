#hotelroomstatus.py

from django.db import models
from information.models import AreaClean

class HotelRoomStatus(models.Model):
    hotel = models.ForeignKey(AreaClean, on_delete=models.CASCADE, related_name="daily_room_status")
    date = models.DateField()
    checkin = models.PositiveIntegerField(default=0)
    checkout = models.PositiveIntegerField(default=0)
    description = models.TextField(blank=True, null=True)
    stay = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ("hotel", "date")

    def __str__(self):
        return f"{self.hotel.name} - {self.date}"
