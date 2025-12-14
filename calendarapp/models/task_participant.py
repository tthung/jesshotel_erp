from django.db import models
from django.conf import settings

class TaskParticipant(models.Model):
    task = models.ForeignKey("calendarapp.TaskManagement", on_delete=models.CASCADE, related_name="participants")
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE)
    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(null=True, blank=True)
    timesheet_id = models.IntegerField(null=True, blank=True)
    timesheet_start = models.DateTimeField(null=True, blank=True)

    def duration_minutes(self):
        if self.left_at and self.timesheet_start:
            minutes = int((self.left_at - self.timesheet_start).total_seconds() / 60)
            return max(1, minutes)  # Luôn trả về ít nhất 1 phút
        return None

    def __str__(self):
        return f"{self.user} on {self.task.title}"