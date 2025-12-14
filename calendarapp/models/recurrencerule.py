from django.db import models

class ByDay(models.Model):
    days = models.CharField(max_length=50, null=True, blank=True)  # Lưu danh sách ngày, ví dụ: "mo", "tu"
    nth_of_period = models.IntegerField(null=True, blank=True)  # Tùy chọn: Lặp theo tuần thứ mấy của tháng

    def __str__(self):
        return f"Days: {self.days}"

class ByMonthDay(models.Model):
    days = models.IntegerField(null=True, blank=True)  # Lưu danh sách ngày trong tháng, ví dụ: 1, 15, 30

    def __str__(self):
        return f"Days in Month: {self.days}"
    
class RecurrenceRule(models.Model):
    frequency = models.CharField(max_length=50)
    interval = models.IntegerField(null=True, blank=True)
    until = models.DateTimeField(null=True, blank=True)
    by_day = models.ForeignKey(ByDay, null=True, blank=True, on_delete=models.CASCADE, related_name="recurrence_rule")
    by_month_day = models.ForeignKey(ByMonthDay, null=True, blank=True, on_delete=models.CASCADE, related_name="recurrence_rule")

    def __str__(self):
        return f"Recurrence Rule: {self.frequency}, Interval: {self.interval or 1}"