#task_master.py

from django.db import models
from django.contrib.auth.models import Group

class TaskMaster(models.Model):
    name = models.CharField(max_length=255, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    group = models.ForeignKey(Group, on_delete=models.SET_NULL, null=True, blank=True)
    active = models.BooleanField(default=True)
    task_type = models.ForeignKey("calendarapp.TaskType", on_delete=models.SET_NULL, null=True, blank=True)
    area = models.ForeignKey("calendarapp.TaskArea", on_delete=models.SET_NULL, null=True, blank=True)
    location_point = models.ForeignKey("calendarapp.LocationPoint", on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Created At', null=True, blank=True)
    created_by = models.ForeignKey(
        "accounts.User", on_delete=models.CASCADE, related_name='created_task_masters', null=True, blank=True
    )
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Updated At', null=True, blank=True)
    updated_by = models.ForeignKey(
        "accounts.User", on_delete=models.CASCADE, related_name='updated_task_masters', null=True, blank=True
    )
    def __str__(self):
        return f"{self.name} - ({self.description})"