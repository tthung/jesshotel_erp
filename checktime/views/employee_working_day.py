from django.shortcuts import render
from django.utils.timezone import localtime
from django.utils import timezone
from django.db.models import Min
from django.contrib.auth.models import Group
from django.contrib.auth.decorators import login_required
from eventcalendar.decorators import role_or_role_required
from calendarapp.models import TaskParticipant
from checktime.models import CheckTime
from ssoegw.models import Employee

@login_required
@role_or_role_required(['admin'])
def employees_working_today(request):
    # Lấy ngày hiện tại theo múi giờ Europe/Warsaw
    today = timezone.localdate()
    today_start = timezone.make_aware(timezone.datetime.combine(today, timezone.datetime.min.time()))
    today_end = timezone.make_aware(timezone.datetime.combine(today, timezone.datetime.max.time()))
    
    # Lấy danh sách user đã check-out trong ngày
    checkouts_today = CheckTime.objects.filter(
        datetime__range=(today_start, today_end),
        is_check="checkout",
        active=True
    ).values_list('user', flat=True)

    # Lấy danh sách check-in sớm nhất cho mỗi user, kèm user info
    earliest_checkins = CheckTime.objects.filter(
        datetime__range=(today_start, today_end),
        is_check="checkin",
        active=True
    ).exclude(user__in=checkouts_today).values(
        'user'
    ).annotate(
        earliest_time=Min('datetime')
    ).order_by('earliest_time')

    # Lấy danh sách user đã check-out trong ngày
    checkins_today = CheckTime.objects.filter(
        is_check="checkin",
        active=True,
        datetime__in=[entry['earliest_time'] for entry in earliest_checkins]
    ).select_related("user").order_by("datetime")

    # Lấy bản ghi CheckTime tương ứng với check-in sớm nhất, bỏ qua user đã checkout
    checkins_today = CheckTime.objects.filter(
        datetime__in=[entry['earliest_time'] for entry in earliest_checkins]
    ).exclude(user__in=checkouts_today).select_related("user").order_by("datetime")

    # Tạo danh sách kết quả
    working_employees = []
    for check in checkins_today:
        try:
            employee = Employee.objects.get(user=check.user)
            groups = employee.groups.all()
            group_names = ", ".join([group.name for group in groups])
            avatar = employee.picture if employee.picture else "/static/assets/img/default-avatar.jpg"
        except Employee.DoesNotExist:
            group_names = "No Group"
            avatar = "{/static/assets/img/default-avatar.jpg"

        # ✅ Thêm danh sách task của người đó hôm nay
        today = timezone.localdate()
        today_start = timezone.make_aware(timezone.datetime.combine(today, timezone.datetime.min.time()))
        today_end = timezone.make_aware(timezone.datetime.combine(today, timezone.datetime.max.time()))

        tasks_today = TaskParticipant.objects.filter(
            user=check.user,
            joined_at__range=(today_start, today_end)
        ).select_related("task")

        task_list = []
        for p in tasks_today:
            task_list.append({
                "title": p.task.title,
                "start": localtime(p.joined_at).strftime("%H:%M:%S"),
                "end": localtime(p.left_at).strftime("%H:%M:%S") if p.left_at else None,
                "duration": p.duration_minutes(),
                "status": "⏳ Doing" if p.left_at is None else "✅ Finished"
            })

        working_employees.append({
            "name": check.user.name or check.user.username,
            "checkin_time": localtime(check.datetime).strftime("%H:%M:%S"),
            "is_check": check.is_check,
            "status": check.status,
            "group_name": group_names,
            "avatar": avatar,
            "task_list": task_list,  # ✅ Truyền xuống template
        })

    return render(request, "checktime/employees_working_today.html", {
        "working_employees": working_employees,
        "today": today,
        'parent': 'pages',
        'segment': 'employees_working_today'
    })