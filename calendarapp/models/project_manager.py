from django.db import models

class ProjectManager(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField()
    update_at = models.DateTimeField(auto_now=True)
    update_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return self.name
