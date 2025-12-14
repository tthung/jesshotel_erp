from django.db import models
from .user import User
from django.utils.timezone import now

class EventLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="log_events")
    full_name = models.CharField(max_length=255, null=True, blank=True)
    action_data = models.CharField(max_length=5000, null=True, blank=True)
    action = models.CharField(max_length=255, null=True, blank=True)
    location = models.ForeignKey('calendarapp.LocationIdentify', on_delete=models.CASCADE, null=True, blank=True)
    ssid = models.CharField(max_length=255, null=True, blank=True)
    bssid = models.CharField(max_length=255, null=True, blank=True)
    ip_address = models.GenericIPAddressField(protocol='both', unpack_ipv4=True, null=True, blank=True)
    client_ip = models.CharField(max_length=255, null=True, blank=True)
    default_gateway = models.CharField(max_length=255, null=True, blank=True)
    datetime = models.DateTimeField(default=now, null=True, blank=True)
    funtion_version = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        verbose_name = "Log Event"
        verbose_name_plural = "Log Events"

    def __str__(self):
        return f"{self.full_name} - IP Address: {self.ip_address} - Client IP {self.client_ip} - Log at location {self.location}"
