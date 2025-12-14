#task_management.py
from django.db import models
from django.contrib.auth.models import Group
from django.db.models import UniqueConstraint, Q

class TaskManagement(models.Model):
    
    # Trạng thái của task
    STATUS_CHOICES = [
        ('needs-action', 'Needs Action'),
        ('in-progress', 'In Progress'),
        ('completed', 'Completed'),
    ]

    title = models.CharField(max_length=255)  # Tên task (parent hoặc sub-task)
    parent_task = models.ForeignKey(
        'self', on_delete=models.CASCADE, null=True, blank=True, related_name='sub_tasks'
    )  # Liên kết đến task cha
    task_type = models.ForeignKey("calendarapp.TaskType", on_delete=models.SET_NULL, null=True, blank=True)
    area = models.ForeignKey("calendarapp.TaskArea", on_delete=models.SET_NULL, null=True, blank=True)
    location_point = models.ForeignKey("calendarapp.LocationPoint", on_delete=models.SET_NULL, null=True, blank=True)
    group = models.ForeignKey(Group, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='needs-action')
    percent_complete = models.IntegerField(default=0)  # Phần trăm hoàn thành (0-100)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name='created_tasks'
    )
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name='updated_tasks'
    )
    start_day = models.DateTimeField(null=True, blank=True)  # Thời gian bắt đầu
    joined_at = models.DateTimeField(null=True, blank=True)  # Thời gian tham gia
    due = models.DateTimeField(null=True, blank=True)    # Thời gian kết thúc
    description = models.TextField(null=True, blank=True)  # Mô tả task

    def __str__(self):
        return f"{self.title} ({self.task_type}) - {self.area}"

    @property
    def progress(self):
        if self.percent_complete == 100:
            return 'completed'
        elif self.percent_complete > 0:
            return 'in-progress'
        return 'needs-action'

    class Meta:
        indexes = [
            models.Index(fields=["location_point"]),
            models.Index(fields=["title", "location_point"]),
        ]
        
        constraints = [
            UniqueConstraint(
                fields=["title", "location_point"],
                condition=Q(parent_task__isnull=True),
                name="uniq_parent_title_per_locationpoint",
            )
        ]