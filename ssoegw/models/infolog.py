from django.db import models
from django.utils.timezone import now
from ssoegw.models.infolog_participant import InfologParticipant

class Infolog(models.Model):
    # Lựa chọn cho trường infolog_type
    INFOLOG_TYPE_CHOICES = [
        ('email', 'Email'),
        ('note', 'Note'),
        ('phone', 'Phone'),
        ('task', 'Task'),
    ]

    # Lựa chọn cho trường status
    STATUS_CHOICES = [
        ('not-started', 'Not Started'),
        ('offer', 'Offer'),
        ('ongoing', 'Ongoing'),
        ('done', 'Done'),
        ('cancelled', 'Cancelled'),
        ('billed', 'Billed'),
        ('template', 'Template'),
        ('nonactive', 'Nonactive'),
        ('archive', 'Archive'),
    ]

    # Lựa chọn cho trường priority
    PRIORITY_CHOICES = [
        (0, 'Low'),
        (1, 'Urgent'),
        (5, 'High'),
        (9, 'Normal'),
    ]

    # Lựa chọn cho trường privacy
    PRIVACY_CHOICES = [
        ('public', 'Public'),
        ('private', 'Private'),
    ]
    
    TIME_ZONE = [
        ('UTC', 'UTC'),
        ('Europe/Warsaw', 'Europe/Warsaw'),
    ]

    infolog_id = models.IntegerField(unique=True, null=True, blank=True)
    uid = models.CharField(max_length=255, blank=True, null=True)
    prod_id = models.CharField(max_length=255, null=True, blank=True)
    title = models.CharField(max_length=255)
    created = models.DateTimeField(default=now, editable=False)
    start = models.DateTimeField(null=True, blank=True)
    due = models.DateTimeField(null=True, blank=True)
    show_without_time = models.BooleanField(default=False)
    time_zone = models.CharField(max_length=50, choices=TIME_ZONE, default='Europe/Warsaw')
    description = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='not-started')
    progress = models.CharField(max_length=50, null=True, blank=True)
    priority = models.IntegerField(choices=PRIORITY_CHOICES, default=9, null=True, blank=True)
    privacy = models.CharField(max_length=50, choices=PRIVACY_CHOICES, default='public')
    infolog_type = models.CharField(max_length=50, choices=INFOLOG_TYPE_CHOICES, default='task')
    infolog_participants = models.ManyToManyField(InfologParticipant, related_name="infologs", blank=True)
    percent_complete = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return self.title
