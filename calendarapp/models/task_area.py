#task_area.py

from django.db import models
from django.contrib.auth.models import Group

class TaskArea(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    group = models.ForeignKey(Group, on_delete=models.SET_NULL, null=True, blank=True)
    active = models.BooleanField(default=True)
    location_point = models.ForeignKey(
        "calendarapp.LocationPoint", on_delete=models.SET_NULL, null=True, blank=True, related_name="areaclean_set"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Created At', null=True, blank=True)
    created_by = models.ForeignKey(
        "accounts.User", on_delete=models.CASCADE, related_name='created_task_areas', null=True, blank=True
    )
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Updated At', null=True, blank=True)
    updated_by = models.ForeignKey(
        "accounts.User", on_delete=models.CASCADE, related_name='updated_task_areas', null=True, blank=True
    )
    def __str__(self):
        return self.name