# location_point.py
from django.db import models
from django.utils.text import slugify
from accounts.models import User

class LocationPoint(models.Model):
    name = models.CharField(max_length=255, unique=True)
    slug = models.SlugField(max_length=255, unique=True, db_index=True)
    active = models.BooleanField(default=True)
    
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_location_points')
    updated_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='updated_location_points')

    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name.strip(), allow_unicode=False)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.slug