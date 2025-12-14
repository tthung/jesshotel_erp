from django.db import models
from django.utils.timezone import now
from accounts.models import User, EventLog
from calendarapp.models import Event

class CheckTime(models.Model):
    log = models.ForeignKey(EventLog, on_delete=models.CASCADE, related_name="checktimes_event_log", null=True, blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="checktimes_user")
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="checktimes_event", null=True, blank=True)
    name = models.CharField(max_length=255)
    is_check = models.CharField(max_length=255)
    status = models.CharField(max_length=255)
    datetime = models.DateTimeField(default=now)
    active = models.BooleanField(default=True)
    
    note = models.TextField(null=True, blank=True)

    class Meta:
        verbose_name = "Check Time"
        verbose_name_plural = "Check Times"

    def __str__(self):
        return f"{self.name} - {self.is_check} at {self.datetime}"