from django.db import models
from django.utils.timezone import now
from accounts.models import User
from ssoegw.models import Employee

class SalaryRecord(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='salary_records')
    salary_type = models.CharField(
        max_length=10,
        choices=[("hour", "Hour"), ("day", "Day"), ("month", "Month")],
        default="month"
    )
    base_salary = models.FloatField(help_text="Base salary", default=0.00)
    bonus_or_penalty = models.FloatField(help_text="Bonus or penalty", default=0.00)
    salary_transfer = models.FloatField(help_text="Salary transfer", default=0.00)
    salary_cash = models.FloatField(help_text="Salary cash", default=0.00)
    total_salary = models.FloatField(help_text="Total salary after calculation", default=0.00)
    updated_at = models.DateTimeField(default=now)
    created_at = models.DateTimeField(default=now)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_salary_records')
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='updated_salary_records')

    def calculate_salary(self, work_time, request):
        """Tính lương dựa trên số giờ hoặc ngày làm việc"""
        if self.salary_type == "hour":
            self.total_salary = self.base_salary * work_time
        elif self.salary_type == "day":
            self.total_salary = self.base_salary * (work_time / 8)  # Giả định một ngày làm 8 tiếng
        elif self.salary_type == "month":
            self.total_salary = self.base_salary  # Lương tháng cố định

        self.total_salary += self.bonus_or_penalty
        
        self.salary_cash = self.total_salary - self.salary_transfer
        
        self.updated_by = request.user
        self.created_by = request.user
        
        self.save()

    def __str__(self):
        return f"{self.employee.user.name} - {self.salary_type} - {self.total_salary}"
