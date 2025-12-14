from django.db import models
from .infolog_participant_role import InfologParticipantRoles

class InfologParticipant(models.Model):
    participant_id = models.CharField(max_length=50)
    name = models.CharField(max_length=255, null=True, blank=True)
    email = models.EmailField(null=True, blank=True)
    kind = models.CharField(max_length=50, null=True, blank=True)
    roles = models.ManyToManyField(InfologParticipantRoles, related_name='participants', blank=True)
    participation_status = models.CharField(max_length=50, null=True, blank=True)

    def __str__(self):
        return self.name if self.name else self.participant_id