from django.db import models

class UserRole(models.Model):
    """ Role model """
    name = models.CharField(max_length=100, unique=True, null=True, blank=True)
    description = models.TextField(max_length=255, blank=True, null=True)

    def __str__(self):
        return self.name