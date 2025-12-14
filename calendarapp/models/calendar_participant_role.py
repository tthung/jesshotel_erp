from django.db import models

class CalendarParticipantRoles(models.Model):
    name = models.CharField(max_length=255, unique=True)
    is_owner = models.BooleanField(default=False)
    is_chair = models.BooleanField(default=False)
    is_attendee = models.BooleanField(default=False)
    is_informational= models.BooleanField(default=False)
    is_optional = models.BooleanField(default=False)

    def __str__(self):
        return self.name