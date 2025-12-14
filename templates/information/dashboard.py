#dashboard.py
from django.utils.timezone import localdate, make_aware, localtime
from datetime import datetime, timedelta, time
from django.shortcuts import render
from django.db.models import Max, Sum, F, Q, Count, Avg, ExpressionWrapper, DurationField
from django.http import JsonResponse, HttpResponse
from django.utils.dateparse import parse_date
from django.contrib.auth.models import Group
from collections import defaultdict
from checktime.models import CheckTime
from calendarapp.models import TaskManagement, TaskParticipant
from accounts.models import EventLog, User
from calendarapp.models import Event
import csv
from calendar import monthrange

def week_monday(d):
    return d - timedelta(days=d.weekday())

def month_start_end(month_str):
    # month_str: 'YYYY-MM'
    year, month = map(int, month_str.split("-"))
    start_date = datetime(year, month, 1).date()
    # end_date: ngày 1 của tháng kế tiếp
    if month == 12:
        end_date = datetime(year + 1, 1, 1).date()
    else:
        end_date = datetime(year, month + 1, 1).date()
    return start_date, end_date

def mondays_in_month(month_str):
    """Trả về list các Monday (date) của tất cả tuần giao với tháng chỉ định."""
    start_date, end_date = month_start_end(month_str)
    # lấy Monday của tuần chứa ngày 1
    cur = week_monday(start_date)
    mondays = []
    while cur < end_date:
        # Chỉ lấy những Monday có (cur .. cur+7) giao với [start_date .. end_date)
        week_end = cur + timedelta(days=7)
        if not (week_end <= start_date or cur >= end_date):
            mondays.append(cur)
        cur += timedelta(days=7)
    return mondays


def dashboard_view(request):
    # CARD 2: Phòng đang được dọn
    tasks = TaskManagement.objects.filter(
        status="in-progress",
    )

    cleaning_info = (
        TaskParticipant.objects
        .filter(task__in=tasks)
        .values("task__title", "user__name", "task__created_at")
        .annotate(updated=Max("timesheet_start"))
        .order_by("-updated")[:5]
    )
    
    groups = Group.objects.all()

    return render(request, "information/dashboard.html", {
        "cleaning_info": cleaning_info,
        "groups": groups,
        "parent": "pages",
        "segment": "dashboard",
        "weekdays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    })

def dashboard_data_api(request):
    today = localdate()
    start_of_day = make_aware(datetime.combine(today, datetime.min.time()))
    end_of_day = start_of_day + timedelta(days=1)

    checkins = CheckTime.objects.filter(
        is_check="checkin", status="success", active=True,
        datetime__range=(start_of_day, end_of_day)
    )
    checkouts = CheckTime.objects.filter(
        is_check="checkout", status="success", active=True,
        datetime__range=(start_of_day, end_of_day)
    )

    checkin_user_ids = set(checkins.values_list("user_id", flat=True))
    checkout_user_ids = set(checkouts.values_list("user_id", flat=True))
    working_user_ids = checkin_user_ids - checkout_user_ids

    recent_checkins = checkins.filter(user_id__in=working_user_ids).order_by('-datetime')[:10]
    tasks = TaskManagement.objects.filter(status="in-progress")

    cleaning_info = (
        TaskParticipant.objects
        .filter(task__in=tasks)
        .values("task__title", "user__name", "task__created_at")
        .annotate(updated=Max("timesheet_start"))
        .order_by("-updated")[:5]
    )

    recent_logs = EventLog.objects.select_related("user").order_by("-datetime")[:10]

    return JsonResponse({
        "recent_checkins": [
            {
                "user": str(c.user),
                "datetime": c.datetime.astimezone().strftime("%d/%m/%Y %H:%M"),
                "group": c.user.employee.groups.first().name if hasattr(c.user, 'employee') and c.user.employee.groups.exists() else "-"
            } for c in recent_checkins
        ],
        "cleaning_info": [
            {
                "task": r["task__title"],
                "user": r["user__name"],
                "created": r["task__created_at"].astimezone().strftime("%d/%m/%Y %H:%M"),
                "updated": r["updated"].astimezone().strftime("%d/%m/%Y %H:%M") if r["updated"] else ""
            } for r in cleaning_info
        ],
        "recent_logs": [
            {
                "user": e.user.name,
                "action": e.action_data,
                "datetime": e.datetime.astimezone().strftime("%d/%m/%Y %H:%M")
            } for e in recent_logs
        ]
    })
    
def get_weekly_event_summary(start_week_date):
    start = make_aware(datetime.combine(start_week_date, time.min))
    end = make_aware(datetime.combine(start_week_date + timedelta(days=7), time.min))

    # 1. Load event để hiển thị từng ngày
    events = Event.objects.filter(
        is_active=True,
        is_deleted=False,
        start__range=(start, end)
    ).select_related("shift").prefetch_related("participants__user")

    summary = {}

    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

    for event in events:
        for participant in event.participants.all():
            user = getattr(participant, "user", None)
            if not user:
                continue

            weekday = localtime(event.start).strftime("%A")
            event_title = event.title or "No Title"
            key = user.id

            if key not in summary:
                summary[key] = {
                    "user": user.name,
                    "username": user.username,
                    "group": user.employee.groups.first().name if hasattr(user, 'employee') and user.employee.groups.exists() else "-",
                    "days": {day: [] for day in weekdays},
                    "total": 0  # sẽ cập nhật từ check_time
                }

            summary[key]["days"][weekday].append(event_title)

    # 2. Load check_time để tính total
    checkins = CheckTime.objects.filter(
        datetime__range=(start, end),
        is_check="checkin",
        status="success",
        active=True,
    ).select_related("user")

    checkouts = CheckTime.objects.filter(
        datetime__range=(start, end),
        is_check="checkout",
        status="success",
        active=True,
    ).select_related("user")

    checkin_map = defaultdict(list)
    checkout_map = defaultdict(list)

    for c in checkins:
        key = (c.user_id, localtime(c.datetime).date())
        checkin_map[key].append(c.datetime)

    for c in checkouts:
        key = (c.user_id, localtime(c.datetime).date())
        checkout_map[key].append(c.datetime)

    for (user_id, day), checkin_times in checkin_map.items():
        checkout_times = checkout_map.get((user_id, day), [])
        if not checkout_times:
            continue

        checkin_time = min(checkin_times)
        checkout_time = max(checkout_times)
        duration_hours = (checkout_time - checkin_time).total_seconds() / 3600

        if user_id not in summary:
            # Nếu người dùng có check-in nhưng không có event, vẫn cần thêm
            user = User.objects.get(id=user_id)
            summary[user_id] = {
                "user": user.name,
                "username": user.username,
                "group": user.employee.groups.first().name if hasattr(user, 'employee') and user.employee.groups.exists() else "-",
                "days": {day: "OFF" for day in weekdays},
                "total": 0
            }

        summary[user_id]["total"] += round(duration_hours, 2)

    # 3. Format days -> str
    for item in summary.values():
        for day in weekdays:
            if isinstance(item["days"][day], list):
                item["days"][day] = ", ".join(item["days"][day]) if item["days"][day] else "OFF"
        
        item["total"] = round(item["total"], 2)

    return sorted(summary.values(), key=lambda x: x["user"])
    
def dashboard_weekly_summary_api(request):
    # Ưu tiên ?start=YYYY-MM-DD nếu có
    start_str = request.GET.get("start")
    month_str = request.GET.get("month")

    if start_str:
        try:
            start_of_week = datetime.strptime(start_str, "%Y-%m-%d").date()
        except ValueError:
            return JsonResponse({"error": "Invalid 'start' format, expected YYYY-MM-DD"}, status=400)
        # chuẩn hóa về Monday
        start_of_week = start_of_week - timedelta(days=start_of_week.weekday())
    elif month_str:
        # lấy Monday đầu tiên của tháng
        m_mondays = mondays_in_month(month_str)
        if not m_mondays:
            return JsonResponse({"weekly_summary": []})
        start_of_week = m_mondays[0]
    else:
        today = localdate()
        start_of_week = today - timedelta(days=today.weekday())

    weekly_data = get_weekly_event_summary(start_of_week)

    group_filter = request.GET.get("group")
    if group_filter:
        weekly_data = [u for u in weekly_data if u["group"] == group_filter]

    return JsonResponse({"weekly_summary": weekly_data, "start_of_week": start_of_week.isoformat()})

def export_weekly_summary_csv(request):
    group_filter = request.GET.get("group")
    start_str = request.GET.get("start")
    month_str = request.GET.get("month")

    if month_str:
        # Name | Date | Start | End | Total (End - Start)
        start_date, end_date = month_start_end(month_str)  # end_date: ngày 1 tháng kế tiếp (exclusive)
        filename = f"monthly_summary_{month_str}.csv"

        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        writer = csv.writer(response)
        writer.writerow(["Name", "Date", "Start", "End", "Total (hours)"])

        start_dt = make_aware(datetime.combine(start_date, time.min))
        end_dt = make_aware(datetime.combine(end_date, time.min))

        events = (
            Event.objects
            .filter(is_active=True, is_deleted=False, start__gte=start_dt, start__lt=end_dt)
            .select_related("shift")
            .prefetch_related("participants__user")
        )

        # {(user_id, date) -> {"start": dt, "end": dt}}
        day_map = {}
        name_map = {}

        for ev in events:
            ev_start = localtime(ev.start)
            ev_end = localtime(ev.end) if ev.end else None
            ev_date = ev_start.date()

            for part in ev.participants.all():
                user = getattr(part, "user", None)
                if not user:
                    continue

                # Lọc group nếu có
                if group_filter:
                    grp = user.employee.groups.first().name if hasattr(user, 'employee') and user.employee.groups.exists() else None
                    if grp != group_filter:
                        continue

                name_map[user.id] = user.name
                key = (user.id, ev_date)
                if key not in day_map:
                    day_map[key] = {"start": ev_start, "end": ev_end or ev_start}
                else:
                    if ev_start < day_map[key]["start"]:
                        day_map[key]["start"] = ev_start
                    if ev_end and (day_map[key]["end"] is None or ev_end > day_map[key]["end"]):
                        day_map[key]["end"] = ev_end
                if day_map[key]["end"] is None:
                    day_map[key]["end"] = day_map[key]["start"]

        # Xuất: sort theo Name rồi Date
        rows = []
        for (user_id, d), rng in day_map.items():
            st = rng["start"]; en = rng["end"] or st
            total_hours = (en - st).total_seconds() / 3600.0
            rows.append([name_map.get(user_id, str(user_id)),
                         d.strftime("%Y-%m-%d"),
                         st.strftime("%H:%M"),
                         en.strftime("%H:%M"),
                         f"{total_hours:.2f}"])
        rows.sort(key=lambda r: (r[0].lower(), r[1]))
        writer.writerows(rows)
        return response

    # =============== WEEKLY MODE ===============
    # start_str có thể không truyền -> lấy tuần hiện tại
    if start_str:
        start_week_date = datetime.strptime(start_str, "%Y-%m-%d").date()
    else:
        start_week_date = localdate()
    # chuẩn hóa Monday
    start_week_date = start_week_date - timedelta(days=start_week_date.weekday())

    filename = f"weekly_summary_{start_week_date.isoformat()}.csv"
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)

    def weekday_label(d):
        # "Mon (28/07)"
        return f"{d.strftime('%a')} ({d.strftime('%d/%m')})"

    # Header luôn có cột Week (lặp lại mỗi dòng)
    day_header = [weekday_label(start_week_date + timedelta(days=i)) for i in range(7)]
    header = ["Week", "Name", "Group"] + day_header + ["Total"]
    writer.writerow(header)

    # Tổng giờ/tuần (lấy từ checkin/checkout như cũ)
    summary = get_weekly_event_summary(start_week_date)
    if group_filter:
        summary = [s for s in summary if s["group"] == group_filter]

    # Khung giờ từng ngày theo Event
    start_dt = make_aware(datetime.combine(start_week_date, time.min))
    end_dt = make_aware(datetime.combine(start_week_date + timedelta(days=7), time.min))
    events = (
        Event.objects
        .filter(is_active=True, is_deleted=False, start__gte=start_dt, start__lt=end_dt)
        .select_related("shift")
        .prefetch_related("participants__user")
    )
    day_times = {}  # (username, "Monday".."Sunday") -> {"start": dt, "end": dt}
    for ev in events:
        ev_start = localtime(ev.start)
        ev_end = localtime(ev.end) if ev.end else None
        wk_name = ev_start.strftime("%A")
        for part in ev.participants.all():
            user = getattr(part, "user", None)
            if not user:
                continue
            if group_filter:
                grp = user.employee.groups.first().name if hasattr(user, 'employee') and user.employee.groups.exists() else None
                if grp != group_filter:
                    continue
            key = (user.username, wk_name)
            if key not in day_times:
                day_times[key] = {"start": ev_start, "end": ev_end or ev_start}
            else:
                if ev_start < day_times[key]["start"]:
                    day_times[key]["start"] = ev_start
                if ev_end and (day_times[key]["end"] is None or ev_end > day_times[key]["end"]):
                    day_times[key]["end"] = ev_end
            if day_times[key]["end"] is None:
                day_times[key]["end"] = day_times[key]["start"]

    def fmt_day(username, week_name):
        key = (username, week_name)
        if key not in day_times:
            return "OFF"
        st = day_times[key]["start"]; en = day_times[key]["end"] or st
        return f"{st.strftime('%H:%M')} - {en.strftime('%H:%M')}"

    week_label = f"{start_week_date.isoformat()} to {(start_week_date + timedelta(days=6)).isoformat()}"

    for s in sorted(summary, key=lambda x: x["user"]):
        writer.writerow([
            week_label,
            s["user"],
            s["group"],
            fmt_day(s["username"], "Monday"),
            fmt_day(s["username"], "Tuesday"),
            fmt_day(s["username"], "Wednesday"),
            fmt_day(s["username"], "Thursday"),
            fmt_day(s["username"], "Friday"),
            fmt_day(s["username"], "Saturday"),
            fmt_day(s["username"], "Sunday"),
            f"{float(s['total']):.2f}",
        ])

    return response

def total_task_manager(request):
    start_str = request.GET.get("start")
    end_str = request.GET.get("end")
    group_filter = request.GET.get("group")

    if not start_str or not end_str:
        today = localdate()
        start = make_aware(datetime.combine(today, time.min))
        end = make_aware(datetime.combine(today, time.max))
    else:
        start = make_aware(datetime.combine(parse_date(start_str), time.min))
        end = make_aware(datetime.combine(parse_date(end_str), time.max))

    participants = TaskParticipant.objects.filter(
        task__status="completed",
        timesheet_start__range=(start, end),
        left_at__isnull=False
    ).select_related("user__employee")

    if group_filter:
        participants = participants.filter(user__employee__groups__name=group_filter)

    participant_stats = participants.annotate(
        duration=ExpressionWrapper(F("left_at") - F("timesheet_start"), output_field=DurationField())
    ).values("user__name").annotate(
        task_count=Count("task", distinct=True),
        total_time=Sum("duration"),
        avg_time=Avg(F("duration"))
    )

    total_tasks = sum(p["task_count"] for p in participant_stats)

    chart_data = {
        "labels": [p["user__name"] for p in participant_stats],
        "task_counts": [p["task_count"] for p in participant_stats],
        "total_times": [int(p["total_time"].total_seconds() // 60) for p in participant_stats],
        "avg_times": [int(p["avg_time"].total_seconds() // 60) for p in participant_stats],
        "total_task_count": total_tasks,
    }

    return JsonResponse(chart_data)

def export_task_report_csv(request):
    start_str = request.GET.get("start")
    end_str = request.GET.get("end")
    group_filter = request.GET.get("group")

    if not start_str or not end_str:
        today = datetime.today().date()
        start = make_aware(datetime.combine(today, time.min))
        end = make_aware(datetime.combine(today, time.max))
    else:
        start = make_aware(datetime.combine(datetime.strptime(start_str, "%Y-%m-%d"), time.min))
        end = make_aware(datetime.combine(datetime.strptime(end_str, "%Y-%m-%d"), time.max))

    participants = (
        TaskParticipant.objects
        .filter(
            task__status="completed",
            timesheet_start__range=(start, end),
            left_at__isnull=False
        )
        .select_related("task", "user__employee")
    )

    if group_filter:
        participants = participants.filter(user__employee__groups__name=group_filter)

    # Lấy các task cha có trong participants
    task_ids = [p.task.id for p in participants]

    # Đổi 'start' -> 'start_day' và bổ sung select_related để tránh N+1
    tasks = (
        TaskManagement.objects
        .filter(id__in=task_ids)
        .select_related("task_type")
        .only("id", "title", "start_day", "updated_at", "status", "percent_complete", "task_type")
    )
    tasks_map = {r.id: r for r in tasks}

    # Sub-task: cũng đổi 'start' -> 'start_day'
    sub_tasks = (
        TaskManagement.objects
        .filter(parent_task_id__in=task_ids)
        .select_related("task_type", "updated_by")
        .only(
            "id", "title", "start_day", "updated_at", "status", "percent_complete",
            "parent_task_id", "updated_by", "task_type"
        )
    )
    sub_map = {}
    for s in sub_tasks:
        sub_map.setdefault(s.parent_task_id, []).append(s)

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="task_{start_str}_to_{end_str}.csv"'

    writer = csv.writer(response)
    writer.writerow([
        "Tasks", "Task Title", "Task Type", "Status", "Completed (%)", "Start",
        "User", "Joined At", "Left At", "Duration (minutes)"
    ])

    for p in participants:
        task = tasks_map.get(p.task.id)
        if not task:
            continue

        duration = p.duration_minutes() or ""

        # Hàng task cha (Start dùng start_day)
        writer.writerow([
            task.title,
            task.title,
            task.task_type.name if getattr(task, "task_type", None) else "",
            task.status,
            task.percent_complete,
            task.start_day.astimezone().strftime("%d/%m/%Y %H:%M") if task.start_day else "",
            p.user.name if p.user else "",
            p.joined_at.astimezone().strftime("%d/%m/%Y %H:%M") if p.joined_at else "",
            p.left_at.astimezone().strftime("%d/%m/%Y %H:%M") if p.left_at else "",
            duration
        ])

        # Các sub-task (Start dùng start_day)
        for sub in sub_map.get(task.id, []):
            user_name = ""
            # chỉ gán user nếu sub.updated_by == người tham gia
            if sub.updated_by_id == (p.user.id if p.user else None):
                user_name = p.user.name

            writer.writerow([
                task.title,
                sub.title,
                sub.task_type.name if getattr(sub, "task_type", None) else "",
                sub.status,
                sub.percent_complete,
                sub.start_day.astimezone().strftime("%d/%m/%Y %H:%M") if sub.start_day else "",
                user_name,
                "",
                sub.updated_at.astimezone().strftime("%d/%m/%Y %H:%M") if sub.updated_at else "",
                ""
            ])

    return response