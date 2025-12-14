# task_management.py
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.models import Group
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Avg, Q, Case, When, IntegerField, Value
from django.core.paginator import Paginator
from django.urls import reverse
from django.utils import timezone
from django.utils.timezone import now
from django.conf import settings
import json
import requests
import pytz
from calendarapp.models import TaskManagement, TaskTemplate, TaskMaster, TaskParticipant, TaskArea, TaskType, LocationPoint
from information.models import CleaningControl, RoomClean
from calendarapp.utils import resolve_location_point
from datetime import timedelta, datetime, time
from accounts.logging_utils import log_event

def local_day_bounds_utc(target_date=None):
    """
    Trả về (start_utc, end_utc) cho 1 ngày local (TIME_ZONE), end là đầu ngày hôm sau.
    Dùng để filter DateTimeField theo ngày local.
    """
    local_tz = pytz.timezone(settings.TIME_ZONE)
    if target_date is None:
        target_date = timezone.localdate()
    start_local = local_tz.localize(datetime.combine(target_date, time.min))
    end_local = start_local + timedelta(days=1)
    return start_local.astimezone(pytz.UTC), end_local.astimezone(pytz.UTC)

def today_utc_range():
    """Trả về (start_utc, end_utc) của ngày hiện tại theo settings.TIME_ZONE, quy về UTC để lọc created_at."""
    local_tz = pytz.timezone(settings.TIME_ZONE)
    today_local = timezone.localdate()
    start_local = local_tz.localize(datetime.combine(today_local, time.min))
    end_local = local_tz.localize(datetime.combine(today_local, time.max))
    # dùng end = start ngày mai cho gọn filter __lt
    end_local = start_local + timedelta(days=1)
    return start_local.astimezone(pytz.UTC), end_local.astimezone(pytz.UTC)

def create_parent_and_subtasks(*, title, group, task_type, area, user, location_point=None, start_at=None):
    
    if start_at is None:
        start_at = timezone.now().astimezone(pytz.timezone(settings.TIME_ZONE))
        
    parent_task = TaskManagement.objects.create(
        title=title,
        task_type=task_type,
        area=area,
        group=group,
        location_point=location_point or (area.location_point if area else None),
        created_by=user,
        updated_by=user,
        start_day=start_at,
        joined_at=None,
        due=None,
        description=title
    )

    # Link về CleaningControl nếu có (ưu tiên match theo location_point)
    try:
        room_q = {"room": title}
        # Nếu có location_point, ưu tiên match RoomClean theo LP
        if location_point:
            room_q["location_point"] = location_point
        room = RoomClean.objects.filter(**room_q).first()
        if room:
            control = CleaningControl.objects.filter(room=room, date=now().date()).first()
            if control:
                control.cleaning_task = parent_task
                control.save(update_fields=["cleaning_task"])
    except Exception:
        pass

    templates_qs = (TaskTemplate.objects
        .filter(default_group=group, task_type=task_type, active=True)
        .filter(Q(area=area) | Q(area__isnull=True))
    )

    if not templates_qs.exists():
        templates_qs = TaskTemplate.objects.filter(default_group=group, task_type=task_type, active=True)

    subs = []
    for t in templates_qs:
        subs.append(TaskManagement(
            title=t.name,
            task_type=t.task_type or task_type,
            area=t.area or area,
            location_point=t.location_point or (t.area.location_point if t.area else location_point) \
                           or (area.location_point if area else location_point),
            parent_task=parent_task,
            group=group,
            created_by=user,
            updated_by=user,
            start_day=parent_task.start_day,
            joined_at=None,
            due=None,
            description=f"Sub-task: {t.name}"
        ))
    if subs:
        TaskManagement.objects.bulk_create(subs)
    else:
        TaskManagement.objects.create(
            title="General cleaning",
            task_type=task_type,
            area=area,
            location_point=location_point or (area.location_point if area else None),
            parent_task=parent_task,
            group=group,
            created_by=user,
            updated_by=user,
            start_day=parent_task.start_day,
            joined_at=None,
            due=None,
            description="Default sub-task (no template matched)"
        )
    return parent_task

@login_required
def qr_open_or_create_task(request, loc, code):
    """
    /erp/<loc>/<code>
    - loc: slug của LocationPoint (vd 'kp47', 'gdansk15')
    - code: số -> phòng; chữ -> non-room task (slug)
    """
    user = request.user
    lp = resolve_location_point(loc)  # có thể None -> fallback nhẹ
    start_utc, end_utc = local_day_bounds_utc()
    
    def room_clean_minutes(room_title, lp, task_type):
        rc = None
        if lp:
            rc = RoomClean.objects.filter(room=room_title, location_point=lp).first()
        if not rc:
            rc = RoomClean.objects.filter(room=room_title).first()
        if not rc:
            return 0
        if task_type and getattr(task_type, "name", "").lower().strip().startswith("cleaning vacant"):
            return rc.time_clean_checkout or 0
        return rc.time_clean_stay or 0

    def start_participation(task):
        existed = task.participants.filter(user=user).first()
        if existed:
            if not task.due and existed.timesheet_start:
                minutes = _room_clean_minutes(task.title, task.location_point, task.task_type)
                task.joined_at = existed.timesheet_start
                task.due = existed.timesheet_start + timedelta(minutes=minutes or 0)
                task.save(update_fields=["due"])
                task.sub_tasks.update(due=task.due)
            return existed.timesheet_id

        warsaw_tz = pytz.timezone(settings.TIME_ZONE)
        start_time = timezone.now().astimezone(warsaw_tz)

        payload = {
            "@type": "timesheet",
            "title": f"{task.title} - {task.description}",
            "start": start_time.isoformat(),
            "duration": 0
        }
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/pretty+json",
            "Prefer": "return=representation"
        }
        resp = requests.post(
            f"{settings.EGROUPWARE_API_URL}{user.username}/timesheet/",
            json=payload,
            headers=headers,
            auth=(user.username, settings.EGROUPWARE_CREDENTIALS['password'])
        )
        if resp.status_code == 201:
            data = resp.json()
            TaskParticipant.objects.create(
                task=task, user=user,
                joined_at=start_time,
                timesheet_id=data["id"],
                timesheet_start=start_time
            )
            # set DUE = joined_at + phút phòng
            minutes = room_clean_minutes(task.title, task.location_point, task.task_type)
            task.joined_at = start_time
            task.due = start_time + timedelta(minutes=minutes or 0)
            task.save(update_fields=["due"])
            task.sub_tasks.update(due=task.due)
            return data["id"]
        return None

    # ----- CASE 1: ROOM -----
    if code.isdigit():
        room_title = code

        # Ưu tiên tìm task theo location_point
        task_qs = TaskManagement.objects.filter(
            parent_task__isnull=True,
            title=room_title,
            start_day__gte=start_utc,
            start_day__lt=end_utc,
        )
        
        if lp:
            task_qs = task_qs.filter(location_point=lp)
            
        task = (task_qs
                .annotate(is_done=Case(
                    When(Q(status="completed") & Q(percent_complete=100), then=Value(1)),
                    default=Value(0), output_field=IntegerField()))
                .order_by('is_done', '-start_day')
                .first())

        if not task:
            hk_group = Group.objects.filter(name__iexact="housekeeping").first()
            task_type = (TaskType.objects.filter(name__iexact="Cleaning vacant rooms").first()
                        or TaskType.objects.filter(name__icontains="Cleaning").first())

            # Chọn area theo LP (ưu tiên) hoặc theo AreaClean của phòng
            area = None
            rc = RoomClean.objects.filter(room=room_title, location_point=lp).first() if lp else None
            if not rc:
                rc = RoomClean.objects.filter(room=room_title).first()
            if rc and rc.location_id:
                area_qs = TaskArea.objects.all()
                if rc.location and rc.location.name:
                    area_qs = area_qs.filter(name__iexact=rc.location.name)
                if lp:
                    area_qs = area_qs.filter(location_point=lp)
                area = area_qs.first()
            if not area:
                area_qs = TaskArea.objects.all()
                if lp:
                    area_qs = area_qs.filter(location_point=lp)
                area = area_qs.first()

            if hk_group and task_type and area:
                # start = thời điểm tạo (scan)
                start_now_local = timezone.now().astimezone(pytz.timezone(settings.TIME_ZONE))
                task = create_parent_and_subtasks(
                    title=room_title, group=hk_group, task_type=task_type,
                    area=area, user=user, location_point=lp or area.location_point,
                    start_at=start_now_local
                )
                log_event(user, 'Create Task', task, request=request)

        if not task:
            messages.error(request, f"Can't find or create task for room {room_title}.")
            return redirect("calendarapp:task_management")

        start_participation(task)
        return redirect(f"{reverse('calendarapp:task_management')}?open_task_id={task.id}&from_qr=1")

    # ----- CASE 2: NON-ROOM (slug text) -----
    pretty_name = code.replace("-", " ").strip().capitalize()
    task_qs = TaskManagement.objects.filter(
        parent_task__isnull=True,
        title__iexact=pretty_name,
        start_day__gte=start_utc,
        start_day__lt=end_utc,
    )
    
    if lp:
        task_qs = task_qs.filter(location_point=lp)
        
    task = task_qs.order_by("-start_day").first()

    if not task:
        # Ưu tiên TaskMaster theo LP
        tm_qs = TaskMaster.objects.filter(name__iexact=pretty_name, active=True)
        if lp:
            tm_qs = tm_qs.filter(Q(location_point=lp) | Q(location_point__isnull=True))
        tm = tm_qs.first()

        if tm and tm.group and tm.task_type and tm.area:
            start_now_local = timezone.now().astimezone(pytz.timezone(settings.TIME_ZONE))
            task = create_parent_and_subtasks(
                title=tm.name, 
                group=tm.group, 
                task_type=tm.task_type, 
                area=tm.area,
                user=user, 
                location_point=tm.location_point or (tm.area.location_point if tm.area else lp),
                start_at=start_now_local
            )
            log_event(user, 'Create Task', task, request=request)
        else:
            user_group = user.employee.groups.first()
            any_type = TaskType.objects.filter(Q(location_point=lp)|Q(location_point__isnull=True)).first() if lp else TaskType.objects.first()
            any_area_qs = TaskArea.objects.all()
            if lp:
                any_area_qs = any_area_qs.filter(location_point=lp)
            any_area = any_area_qs.first()
            if user_group and any_type and any_area:
                task = create_parent_and_subtasks(
                    title=pretty_name,
                    group=user_group,
                    task_type=any_type,
                    area=any_area,
                    user=user,
                    location_point=lp or any_area.location_point
                )
                log_event(user, 'Create Task', task, request=request)

    if not task:
        messages.error(request, f"Can't find or create task '{pretty_name}', missing configuration.")
        return redirect("calendarapp:task_management")

    start_participation(task)
    return redirect(f"{reverse('calendarapp:task_management')}?open_task_id={task.id}&from_qr=1")

@login_required
def qr_open_or_create_task_legacy(request, code):
    # Giữ tương thích link cũ: mặc định loc='kp47'
    return qr_open_or_create_task(request, 'kp47', code)

@csrf_exempt
@login_required
def task_list(request):
    user = request.user
    user_roles = list(user.employee.roles.values_list('name', flat=True))
    user_groups = user.employee.groups.all()
    user_group_ids = [g.id for g in user_groups]
    user_group_names = [g.name for g in user_groups]

    is_admin = user.is_superuser or "admin" in user_roles
    is_manager = user.is_manager or "manager" in user_roles or user_groups
    
    can_add_task = user.is_superuser or user.is_manager or user.employee.groups.filter(name="reception").exists()

    # Lấy task_master phù hợp theo quyền
    task_management = TaskManagement.objects.all()
    task_masters = TaskMaster.objects.all().order_by("name")

    # Lọc task_type_choices theo group
    group_type_map = {
        "reception": [
            "Cleaning vacant rooms", "Reception day shift", "Reception night shift"
        ],
        "housekeeping": [
            "Cleaning occupied rooms", "Cleaning public areas", "Cleaning SPA area"
        ],
        "nem.af": [
            "Preparing breakfast buffet", "Closing and cleaning restaurant"
        ]
    }

    # Bắt đầu từ danh sách trống
    filtered_types = set()

    if is_admin:
        task_types = TaskType.objects.all()
    else:
        for group_name, allowed_types in group_type_map.items():
            if group_name in user_group_names:
                filtered_types.update(allowed_types)

        # Build lại `task_types` dạng tuple như ban đầu
        task_types = TaskType.objects.filter(name__in=filtered_types)
        
    return render(request, "calendarapp/task_management.html", {
        'task_management': task_management,
        'task_masters': task_masters,
        'task_types': task_types,
        'parent': 'pages',
        'segment': 'task_management',
        'can_add_task': can_add_task,
    })

@login_required
def fetch_tasks(request):
    user = request.user
    user_roles = list(user.employee.roles.values_list('name', flat=True))
    user_groups = user.employee.groups.all()
    user_group_names = list(user_groups.values_list("name", flat=True))
    status_filter = request.GET.get("status", "")
    page = int(request.GET.get("page", 1))
    per_page = int(request.GET.get("per_page", 50))  # mặc định 50 task mỗi trang

    is_admin = user.is_superuser or "admin" in user_roles
    is_manager = user.is_manager or "manager" in user_roles or user_groups.filter(name="manager").exists()

    tasks = TaskManagement.objects.filter(parent_task__isnull=True)

    if is_admin or is_manager:
        if status_filter:
            tasks = tasks.filter(status=status_filter)

    elif "reception" in user_group_names:
        groups_to_see = Group.objects.filter(name__in=["reception", "housekeeping"])
        tasks = tasks.filter(group__in=groups_to_see)
        if status_filter and status_filter != "completed":
            tasks = tasks.filter(status=status_filter)
        else:
            tasks = tasks.filter(status__in=["needs-action", "in-progress", "completed"])

    else:
        tasks = tasks.filter(
            group__in=user_groups,
            percent_complete__lt=100,
            status__in=["needs-action", "in-progress"]
        )

    tasks = tasks.annotate(
        is_done=Case(
            When(Q(status="completed") & Q(percent_complete=100), then=Value(1)),
            default=Value(0),
            output_field=IntegerField()
        )
    ).order_by('is_done', '-created_at')
    
    print ("tasks", tasks)

    paginator = Paginator(tasks, per_page)
    page_obj = paginator.get_page(page)

    task_data = {}

    for task in page_obj:
        participants = task.participants.all()
        timesheet_info = []

        for p in participants:
            timesheet_info.append({
                "user": p.user.name,
                "timesheet_start": p.timesheet_start.isoformat() if p.timesheet_start else None,
                "total_minutes": p.duration_minutes() if p.duration_minutes() else None,
            })

        task_data[task.id] = {
            "id": task.id,
            "title": task.title,
            "progress": task.progress,
            "percentComplete": task.percent_complete,
            "created": task.created_at.isoformat() if task.created_at else None,
            "updated": task.updated_at.isoformat() if task.updated_at else None,
            "participants": [p.user.name for p in participants],
            "timesheet_info": timesheet_info,
            "is_done": task.is_done
        }

    return JsonResponse({
        "tasks": task_data,
        "page": page_obj.number,
        "num_pages": paginator.num_pages,
        "total_tasks": paginator.count,
        "has_next": page_obj.has_next(),
        "has_previous": page_obj.has_previous()
    })

@login_required
def fetch_subtasks(request, task_id):
    try:
        parent_task = TaskManagement.objects.get(id=task_id, parent_task__isnull=True)
        sub_tasks = TaskManagement.objects.filter(parent_task=parent_task)  # Thay vì parent_task.sub_tasks.all()
        
        sub_task_data = [
            {
                "id": sub.id,
                "title": sub.title,
                "progress": sub.progress,
                "percentComplete": sub.percent_complete,
            }
            for sub in sub_tasks
        ]
        
        return JsonResponse({
            "parent_title": parent_task.title,
            "sub_tasks": sub_task_data
        })
    except TaskManagement.DoesNotExist:
        return JsonResponse({"error": "Task not found"}, status=404)

@csrf_exempt
@login_required
@require_http_methods(["PATCH"])
def batch_update_tasks(request):
    try:
        data = json.loads(request.body)
        tasks_to_update = data.get("tasks", [])
        
        for task_data in tasks_to_update:
            task_id = task_data.get("id")
            progress = task_data.get("progress")
            percent_complete = task_data.get("percentComplete")
            
            TaskManagement.objects.filter(id=task_id).update(
                status=progress,
                percent_complete=percent_complete,
                updated_by=request.user,
                updated_at=now()
            )
        
        # Cập nhật parent task nếu tất cả sub-task hoàn thành
        for task_data in tasks_to_update:
            task = TaskManagement.objects.get(id=task_data["id"])
            if task.parent_task:
                parent = task.parent_task
                all_sub_completed = all(sub.progress == "completed" for sub in parent.sub_tasks.all())
                parent.status = "completed" if all_sub_completed else "in-progress"
                parent.percent_complete = 100 if all_sub_completed else parent.sub_tasks.aggregate(avg=Avg('percent_complete'))['avg'] or 0
                parent.save()
                
                log_event(request.user, 'Update Task', parent, request=request)
                
                if parent.status == "completed":
                    participants = parent.participants.filter(left_at__isnull=True)
                    for p in participants:
                        p.left_at = timezone.now()
                        if p.timesheet_id and p.timesheet_start:
                            duration_minutes = int((p.left_at - p.timesheet_start).total_seconds() / 60)
                            payload = {"duration": duration_minutes}
                            headers = {"Content-Type": "application/json"}
                            response = requests.patch(
                                f"{settings.EGROUPWARE_API_URL}{p.user.username}/timesheet/{p.timesheet_id}",
                                json=payload,
                                headers=headers,
                                auth=(p.user.username, settings.EGROUPWARE_CREDENTIALS['password'])
                            )
                        p.save()
        
        return JsonResponse({"success": True, "message": "Tasks updated successfully"})
    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)}, status=400)
    
@login_required
@require_http_methods(["POST"])
def start_task_participation(request):
    task_id = request.POST.get("task_id")
    task = get_object_or_404(TaskManagement, pk=task_id)
    user = request.user

    existing = TaskParticipant.objects.filter(task=task, user=user).first()
    if existing:
        return JsonResponse({"success": True, "message": "Already joined task", "timesheet_id": existing.timesheet_id})

    warsaw_tz = pytz.timezone(settings.TIME_ZONE)
    start_time = timezone.now().astimezone(warsaw_tz)

    payload = {
        "@type": "timesheet",
        "title": f"{task.title} - {task.description}",
        "start": start_time.isoformat(),
        "duration": 0
    }
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/pretty+json",
        "Prefer": "return=representation"
    }

    response = requests.post(
        f"{settings.EGROUPWARE_API_URL}{user.username}/timesheet/",
        json=payload,
        headers=headers,
        auth=(user.username, settings.EGROUPWARE_CREDENTIALS['password'])
    )
    log_event(user, 'Join Task', task, request=request)

    if response.status_code == 201:
        data = response.json()
        TaskParticipant.objects.create(
            task=task,
            user=user,
            joined_at=start_time,
            timesheet_id=data["id"],
            timesheet_start=start_time
        )
        if not task.due:
            def room_minutes(task):
                rc = None
                if task.location_point:
                    rc = RoomClean.objects.filter(room=task.title, location_point=task.location_point).first()
                if not rc:
                    rc = RoomClean.objects.filter(room=task.title).first()
                if not rc:
                    return 0
                if task.task_type and task.task_type.name.lower().strip().startswith("cleaning vacant"):
                    return rc.time_clean_checkout or 0
                return rc.time_clean_stay or 0
            task.due = start_time + timedelta(minutes=room_minutes(task))
            task.save(update_fields=["due"])
            task.sub_tasks.update(due=task.due)
        return JsonResponse({"success": True, "message": "Participation started"})
    else:
        return JsonResponse({"error": "Failed to create timesheet"}, status=500)