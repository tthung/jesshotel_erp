from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils.timezone import now, localtime
from django.views.decorators.csrf import csrf_exempt
from datetime import datetime, timedelta
import json
from checktime.models import SalaryRecord, CheckTime
from ssoegw.models import Employee
from django.contrib.auth.models import Group

@login_required
def salary_calculation_view(request):
    """View hiển thị bảng tính lương với múi giờ chính xác"""
    # Lấy tháng & năm từ request (hoặc lấy tháng/năm hiện tại nếu không có)
    month = int(request.GET.get("month", localtime(now()).month))
    year = int(request.GET.get("year", localtime(now()).year))

    group_id = request.GET.get("group_id", None)
    employees = Employee.objects.all()

    if group_id:
        try:
            group_id = int(group_id)
            employees = employees.filter(groups__id=group_id)
        except ValueError:
            employees = Employee.objects.none()

    groups = Group.objects.all()

    # Tính tổng giờ làm và tổng ngày làm việc theo tháng & năm
    employee_hours = {}
    employee_days = {}

    for emp in employees:
        check_times = CheckTime.objects.filter(
            user=emp.user,
            status="success"
        ).order_by("datetime")

        # Chuyển `datetime` về múi giờ cục bộ trước khi lọc
        check_times = [c for c in check_times if localtime(c.datetime).month == month and localtime(c.datetime).year == year]

        print(f"CheckTimes for {month}/{year} - Employee {emp.user.username}: {len(check_times)} records")

        total_hours = 0
        worked_hours = timedelta()
        working_days = {}  

        checkin_time = None

        for entry in check_times:
            work_date = localtime(entry.datetime).date()  # 📌 Chuyển về múi giờ cục bộ

            if entry.is_check == "checkin":
                checkin_time = entry.datetime
                if work_date not in working_days:
                    working_days[work_date] = {"checkin": 0, "checkout": 0}
                working_days[work_date]["checkin"] += 1

            elif entry.is_check == "checkout" and checkin_time:
                worked_hours = (entry.datetime - checkin_time).total_seconds() / 3600
                total_hours += worked_hours
                checkin_time = None

                if work_date in working_days:
                    working_days[work_date]["checkout"] += 1
                    
        print("Working hours for employee: ", worked_hours)
        print("Total hours for employee: ", total_hours)
        print("Working days for employee: ", working_days)

        # Chỉ đếm ngày có cả check-in & check-out
        total_days = sum(1 for day in working_days.values() if day["checkin"] > 0 and day["checkout"] > 0)
        
        employee_hours[emp.user.id] = total_hours
        employee_days[emp.user.id] = total_days

    print(f"Valid check times for month {month} and year {year}: {employee_hours}")
    print(f"Valid working days for month {month} and year {year}: {employee_days}")

    salary_data = []
    for emp in employees:
        work_hours = employee_hours.get(emp.user.id, 0)
        total_days = employee_days.get(emp.user.id, 0)
        
        if work_hours > 0:
            salary_record, created = SalaryRecord.objects.get_or_create(
                employee=emp,
                defaults={
                    "salary_type": "hour",
                    "base_salary": 0.00,
                    "bonus_or_penalty": 0.00,
                    "salary_transfer": 0.00,
                    "salary_cash": 0.00
                }
            )
            salary_record.calculate_salary(work_hours, request)
            
            salary_data.append({
                'employee': emp,
                'salary_type': salary_record.salary_type,
                'base_salary': salary_record.base_salary,
                'bonus_or_penalty': salary_record.bonus_or_penalty,
                'salary_transfer': salary_record.salary_transfer,
                'salary_cash': salary_record.salary_cash,
                'total_salary': salary_record.total_salary,
                'work_hours': work_hours,
                'total_working_days': total_days
            })

    print(f"Final Salary Data for month {month} and year {year}: {salary_data}")
    
    # Tạo phạm vi tháng và năm cho filter trên giao diện
    month_range = range(1, 13)
    current_year = datetime.now().year
    year_range = range(current_year - 5, current_year + 1)

    return render(request, 'checktime/salary_calculation.html', {
        'salary_data': salary_data,
        'groups': groups,
        "current_month": month,
        "current_year": year,
        "month_range": month_range,
        "year_range": year_range,
    })

@csrf_exempt
@login_required
def update_salary(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            employee_id = data.get("employee_id")
            salary_type = data.get("salary_type")
            base_salary = float(data.get("base_salary"))
            bonus_or_penalty = float(data.get("bonus_or_penalty"))
            salary_transfer = float(data.get("salary_transfer", base_salary * 0.5))  # Mặc định 50%
            salary_cash = float(data.get("salary_cash", base_salary * 0.5))  # Mặc định 50%

            employee = Employee.objects.get(id=employee_id)

            salary_record, created = SalaryRecord.objects.get_or_create(
                employee=employee,
                defaults={
                    "salary_type": salary_type,
                    "base_salary": base_salary,
                    "bonus_or_penalty": bonus_or_penalty,
                    "salary_transfer": salary_transfer,
                    "salary_cash": salary_cash
                }
            )

            if not created:
                salary_record.salary_type = salary_type
                salary_record.base_salary = base_salary
                salary_record.bonus_or_penalty = bonus_or_penalty
                salary_record.salary_transfer = salary_transfer
                salary_record.salary_cash = salary_cash
                salary_record.save()

            return JsonResponse({"message": "Cập nhật lương thành công!"}, status=200)
        except Employee.DoesNotExist:
            return JsonResponse({"error": "Không tìm thấy nhân viên"}, status=400)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "Invalid request"}, status=400)