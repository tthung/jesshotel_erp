from django.contrib.auth.models import Group
from django.db import models

class ExtendedGroup(models.Model):
    group = models.OneToOneField(Group, on_delete=models.CASCADE, related_name="extended_group")
    egroupware_group_id = models.IntegerField(null=True, blank=True, unique=True)
    email_manager = models.EmailField(null=True, blank=True)

    def __str__(self):
        return f"{self.group.name} (EGroupware ID: {self.egroupware_group_id})"