from django.db import models

class LocationIdentify(models.Model):
    name = models.CharField(max_length=100, null=True, blank=True)
    client_ip = models.CharField(max_length=100, unique=True, null=True, blank=True)
    ssid = models.CharField(max_length=100, null=True, blank=True)
    bssid = models.CharField(max_length=100, null=True, blank=True)
    default_gateway = models.CharField(max_length=100, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    update_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return self.ssid

    class Meta:
        app_label = 'calendarapp'