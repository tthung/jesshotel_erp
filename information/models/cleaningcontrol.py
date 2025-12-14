#cleaningcontrol.py

from django.db import models
from accounts.models import User
from information.models import RoomClean
from calendarapp.models import TaskManagement

class CleaningControl(models.Model):
    room = models.ForeignKey(RoomClean, on_delete=models.CASCADE, related_name="cleaning_controls")
    date = models.DateField()

    # Nhân viên sẽ điền vào 2 trường này
    guest_checkin = models.CharField(max_length=100, blank=True, null=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="user_cleaning_controls")
    checkin = models.BooleanField(default=False)
    checkout = models.BooleanField(default=False)
    stay = models.BooleanField(default=False)
    already_checkout = models.BooleanField(default=False)
    note_1 = models.TextField(blank=True, null=True)
    note_2 = models.TextField(blank=True, null=True)
    cleaning_task = models.ForeignKey(TaskManagement,null=True, blank=True,on_delete=models.SET_NULL,related_name="cleaning_control_entry")

    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="updated_cleaning_controls")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("room", "date")

    def __str__(self):
        return f"{self.date} - {self.room.room}"
