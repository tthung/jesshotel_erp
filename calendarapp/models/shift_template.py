from django.db import models
from django.contrib.auth.models import Group 

class ShiftTemplate(models.Model):
    name = models.CharField(max_length=100, null=True, blank=True)
    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        related_name='group_shift_templates',  # Đổi tên related_name
        null=True,
        blank=True
    )
    start = models.TimeField(null=True, blank=True)
    end = models.TimeField(null=True, blank=True)
    is_night_shift = models.BooleanField(default=False, null=True, blank=True)
    active = models.BooleanField(default=True)
    creator = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='creator_shift_templates',  # Đổi tên related_name
        null=True,
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_by = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='updater_shift_templates',  # Đổi tên related_name
        null=True,
        blank=True
    )
    updated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} | {self.start} to {self.end}"
    
    def get_start_time(self):
        return self.start.strftime('%H:%M:%S')
    
    def get_end_time(self):
        return self.end.strftime('%H:%M:%S')