from datetime import datetime, timedelta
from django.utils.timezone import now
from django.db import models
from django.db.models import F, Case, When, Value, DateTimeField, ExpressionWrapper
from django.urls import reverse
from calendarapp.models import EventAbstract
from accounts.models import User
import isodate

class EventManager(models.Manager):
    def get_all_events(self):
        return self.filter(is_active=True, is_deleted=False)

    def get_user_all_events(self, email):
        return self.filter(
            is_active=True, 
            is_deleted=False, 
            participants__email=email
        ).distinct()

    def get_user_running_events(self, email):
        current_time = now()
        return self.filter(
            is_active=True,
            is_deleted=False,
            participants__email=email,
            start__lte=current_time,  # Đã bắt đầu
            end__gte=current_time     # Chưa kết thúc
        ).distinct().order_by("start")

    def get_user_upcoming_events(self, email):
        return self.filter(
            is_active=True,
            is_deleted=False,
            participants__email=email,
            start__gt=now()
        ).distinct().order_by("start")
        
    def get_user_completed_events(self, email):
        current_time = now()
        return self.filter(
            is_active=True,
            is_deleted=False,
            participants__email=email,
            start__lte=current_time,
            end__lte=current_time     # Đã kết thúc
        ).distinct().order_by("start")

class Event(EventAbstract):
    TIME_ZONE = [
        ('UTC', 'UTC'),
        ('Europe/Warsaw', 'Europe/Warsaw'),
    ]
    
    DURATION = [
        ('PT15M', '15 minutes'),
        ('PT30M', '30 minutes'),
        ('PT1H', '1 hour'),
        ('PT1H30M', '1 hour 30 minutes'),
        ('PT2H', '2 hours'),
        ('PT2H30M', '2 hours 30 minutes'),
        ('PT3H', '3 hours'),
        ('PT3H30M', '3 hours 30 minutes'),
        ('PT4H', '4 hours'),
        ('PT4H30M', '4 hours 30 minutes'),
        ('PT5H', '5 hours'),
        ('PT5H30M', '5 hours 30 minutes'),
        ('PT6H', '6 hours'),
        ('PT6H30M', '6 hours 30 minutes'),
        ('PT7H', '7 hours'),
        ('PT7H30M', '7 hours 30 minutes'),
        ('PT8H', '8 hours'),
        ('PT8H30M', '8 hours 30 minutes'),
        ('PT9H', '9 hours'),
        ('PT9H30M', '9 hours 30 minutes'),
        ('PT10H', '10 hours'),
        ('PT10H30M', '10 hours 30 minutes'),
        ('PT11H', '11 hours'),
        ('PT11H30M', '11 hours 30 minutes'),
        ('PT12H', '12 hours'),
        ('PT12H30M', '12 hours 30 minutes'),
        ('PT13H', '13 hours'),
        ('PT13H30M', '13 hours 30 minutes'),
        ('PT14H', '14 hours'),
        ('PT14H30M', '14 hours 30 minutes'),
        ('PT15H', '15 hours'),
        ('PT15H30M', '15 hours 30 minutes'),
        ('PT16H', '16 hours'),
        ('PT16H30M', '16 hours 30 minutes'),
        ('PT17H', '17 hours'),
        ('PT17H30M', '17 hours 30 minutes'),
        ('PT18H', '18 hours'),
        ('PT18H30M', '18 hours 30 minutes'),
        ('PT19H', '19 hours'),
        ('PT19H30M', '19 hours 30 minutes'),
        ('PT20H', '20 hours'),
        ('PT20H30M', '20 hours 30 minutes'),
        ('PT21H', '21 hours'),
        ('PT21H30M', '21 hours 30 minutes'),
        ('PT22H', '22 hours'),
        ('PT22H30M', '22 hours 30 minutes'),
        ('PT23H', '23 hours'),
        ('PT23H30M', '23 hours 30 minutes'),
        ('PT24H', '24 hours'),
    ]
    
    calendar_id = models.IntegerField(unique=True, null=True, blank=True)
    prod_id = models.CharField(max_length=255, null=True, blank=True)
    uid = models.CharField(max_length=255, null=True, blank=True)
    sequence = models.IntegerField(null=True, blank=True)
    created = models.DateTimeField(null=True, blank=True)
    updated = models.DateTimeField(default=now, editable=False)
    title = models.CharField(max_length=255, null=True, blank=True, default=None)
    start = models.DateTimeField(null=True, blank=True)
    end = models.DateTimeField(null=True, blank=True)
    time_zone = models.CharField(max_length=100, choices=TIME_ZONE, default='Europe/Warsaw')
    duration = models.CharField(max_length=50, choices=DURATION, default='PT11H')
    show_without_time = models.BooleanField(default=False, null=True, blank=True)
    free_busy_status = models.CharField(max_length=50, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=50, null=True, blank=True)
    priority = models.IntegerField(null=True, blank=True)
    privacy = models.CharField(max_length=50, null=True, blank=True)
    participants = models.ManyToManyField('calendarapp.CalendarParticipant', blank=True)
    recurrence_rules = models.ManyToManyField('calendarapp.RecurrenceRule', blank=True)
    shift = models.ForeignKey('calendarapp.ShiftTemplate', on_delete=models.SET_NULL, null=True, blank=True)

    objects = EventManager()

    def __str__(self):
        return f"{self.title} - ({self.start} to {self.end})"

    def get_absolute_url(self):
        return reverse("calendarapp:event-detail", args=[self.id])

    @property
    def get_html_url(self):
        url = reverse("calendarapp:event-detail", args=[self.id])
        return f'<a href="{url}"> {self.title} </a>'
    
    @property
    def end_time(self):
        if self.recurrence_rules.exists():
            return self.recurrence_rules.first().until
        if self.duration:
            return self.start + timedelta(seconds=self.parse_duration())
        return None

    def parse_duration(self):
        # Parse duration from ISO8601 format (e.g., PT1H) into seconds
        try:
            duration_obj = isodate.parse_duration(self.duration)
            return int(duration_obj.total_seconds())
        except Exception:
            return 0