# cleaningcontrol.py
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_GET
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.utils.timezone import localtime
from django.http import JsonResponse
from django.conf import settings
from django.db.models import Q
from django.forms.models import model_to_dict
from collections import defaultdict
from accounts.models import User
from accounts.logging_utils import log_event
from datetime import timedelta, datetime, time
from information.models import RoomClean, CleaningControl, HotelRoomStatus, AreaClean
from django.contrib.auth.models import Group
from calendarapp.models import TaskType, TaskArea
from calendarapp.views import create_parent_and_subtasks
from webpush import send_user_notification
import json
import pytz

def can_edit_date(user, date_obj):
    if getattr(user, "is_superuser", False):
        return True
    return date_obj == timezone.localdate()

@login_required
def cleaning_control_view(request):
    selected_date = request.GET.get("date")
    if not selected_date:
        selected_date = timezone.now().date().strftime('%Y-%m-%d')
    else:
        selected_date = selected_date[:10]

    date_obj = datetime.strptime(selected_date, "%Y-%m-%d").date()
    today = timezone.localdate()

    rooms = RoomClean.objects.order_by("room")
    controls = {c.room_id: c for c in CleaningControl.objects.filter(date=date_obj)}
    data = []
    for room in rooms:
        control = controls.get(room.id)
        if not control and date_obj == today:
            control = CleaningControl.objects.create(date=date_obj, room=room)

        # đọc status an toàn khi control có thể None
        if control and control.cleaning_task:
            pct = control.cleaning_task.percent_complete
            clean_status = "Done (100%)" if pct == 100 else f"{pct}%"
        else:
            clean_status = "0%"

        data.append({
            "room_id": room.id,
            "room": room.room,
            "checkin": bool(control and control.checkin),
            "checkout": bool(control and control.checkout),
            "stay": bool(control and control.stay),
            "guest_checkin": (control.guest_checkin if control else "") or "",
            "already_checkout": bool(control and control.already_checkout),
            "note_1": (control.note_1 if control else "") or "",
            "note_2": (control.note_2 if control else "") or "",
            "user_id": control.user_id if control else None,
            "clean_status": clean_status,
        })
        
    if request.user.is_superuser or request.user.is_manager or 'reception' in request.user.employee.groups.values_list('name', flat=True):
        datas = data
    else:
        datas = [d for d in data if d['user_id'] == request.user.id]

    hotels = AreaClean.objects.filter(is_active=True)
    hotel_status = {}

    for hotel in hotels:
        status_obj, _ = HotelRoomStatus.objects.get_or_create(hotel=hotel, date=date_obj)
        hotel_status[hotel.id] = {
            "name": hotel.name,
            "checkin": status_obj.checkin,
            "checkout": status_obj.checkout,
            "stay": status_obj.stay,
            "description": status_obj.description or "",
        }
    
    user_roles = request.user.employee.roles.values_list('name', flat=True)
    group_roles = [g.name.lower() for g in request.user.employee.groups.all()]

    if request.user.is_superuser or 'admin' in user_roles:
        users = User.objects.filter(is_active=True).order_by('name')
    elif request.user.is_manager or 'manager' in user_roles:
        user_groups = request.user.employee.groups.all()
        users = User.objects.filter(employee__groups__in=user_groups, is_active=True).order_by('name')
    else:
        users = User.objects.filter(is_active=True, id=request.user.id).order_by('name')
        
    users_views_all = User.objects.filter(is_active=True).order_by('name')
    
    role = None
    if 'housekeeping' in group_roles:
        role = 'housekeeping'
    elif 'reception' in group_roles:
        role = 'reception'

    return render(request, "information/cleaning_control_table.html", {
        "selected_date": selected_date,
        "data": datas,
        "users": users,
        "users_views_all": users_views_all,
        "role": role,
        "hotel_status": hotel_status,
        "vapid_key": settings.WEBPUSH_SETTINGS["VAPID_PUBLIC_KEY"],
        "can_edit": can_edit_date(request.user, date_obj),
        "parent": "pages",
        "segment": "cleaning_control",
    })

@csrf_exempt
@login_required
def hotel_status_update(request):
    if request.method == "POST":
        data = json.loads(request.body)
        date = datetime.strptime(data.get("date"), "%Y-%m-%d").date()
        
        if not can_edit_date(request.user, date):
            return JsonResponse({"success": False, "error": "Past dates are locked"}, status=403)
        
        hotel_id = data.get("hotel_id")
        field = data.get("field")
        value = data.get("value")

        status_obj, _ = HotelRoomStatus.objects.get_or_create(hotel_id=hotel_id, date=date)

        if field in ["checkin", "checkout", "stay"]:
            setattr(status_obj, field, int(value))
        elif field == "description":
            status_obj.description = value
        else:
            return JsonResponse({"success": False, "error": "Invalid field"})

        status_obj.save()
        log_event(request.user, 'Edit Hotel Status', status_obj, request=request)
        return JsonResponse({"success": True})

@csrf_exempt
@login_required
def cleaning_control_update(request):
    if request.method == "POST":
        data = json.loads(request.body)
        date = datetime.strptime(data.get("date"), "%Y-%m-%d").date()
        
        if not can_edit_date(request.user, date):
            return JsonResponse({"success": False, "error": "Past dates are locked"}, status=403)
        
        room_id = data.get("room_id")
        field = data.get("field")
        value = data.get("value")

        control, _ = CleaningControl.objects.get_or_create(room_id=room_id, date=date)

        if field == "guest_checkin":
            control.guest_checkin = value
            
        elif field == "user":
            old_user_id = control.user_id
            
            # Nếu value là None, '', 0 hoặc '0' -> xóa user khỏi phòng
            if not value:
                control.user = None
                control.updated_at = timezone.now()
                control.save()

                if old_user_id:
                    try:
                        old_user = User.objects.get(id=old_user_id)
                        payload_old = {
                            "head": "You have been removed from the task",
                            "body": f"You have been removed from room {control.room.room}",
                            "icon": "https://jesshotel.eu/erp/static/assets/img/jess-favicon.ico",
                            "url": f"/erp/information/cleaning-control/?date={date.strftime('%Y-%m-%d')}"
                        }
                        send_user_notification(user=old_user, payload=payload_old, ttl=1000)
                    except User.DoesNotExist:
                        pass

                return JsonResponse({"success": True, "message": "User removed from the room"})

            try:
                user_obj = User.objects.get(id=value)
                control.user = user_obj
                control.updated_at = timezone.now()
                control.save()

                date_format = localtime(control.updated_at).strftime('%d/%m/%Y %H:%M')

                # Thông báo cho người mới
                payload_new = {
                    "head": "You have been assigned a new task",
                    "body": f"You have been assigned room {control.room.room} on {date_format}",
                    "icon": "https://jesshotel.eu/erp/static/assets/img/jess-favicon.ico",
                    "url": f"/erp/information/cleaning-control/?date={date.strftime('%Y-%m-%d')}"
                }
                send_user_notification(user=user_obj, payload=payload_new, ttl=1000)

                # Thông báo cho người cũ nếu bị remove
                if old_user_id and old_user_id != user_obj.id:
                    try:
                        old_user = User.objects.get(id=old_user_id)
                        payload_old = {
                            "head": "You have been removed from the task",
                            "body": f"You have been removed from room {control.room.room}",
                            "icon": "https://jesshotel.eu/erp/static/assets/img/jess-favicon.ico",
                            "url": f"/erp/information/cleaning-control/?date={date.strftime('%Y-%m-%d')}"
                        }
                        send_user_notification(user=old_user, payload=payload_old, ttl=1000)
                    except User.DoesNotExist:
                        pass

            except User.DoesNotExist:
                return JsonResponse({"success": False, "error": "User not found"})

        elif field in ["stay", "checkin", "checkout", "already_checkout"]:
            new_value = value in ["true", True]
            old_value = getattr(control, field)

            if new_value != old_value:
                setattr(control, field, new_value)

                hotel = control.room.location
                if hotel:
                    status_obj, _ = HotelRoomStatus.objects.get_or_create(hotel=hotel, date=date)
                    current_count = getattr(status_obj, field, 0)
                    if new_value:
                        setattr(status_obj, field, current_count + 1)
                    else:
                        setattr(status_obj, field, max(current_count - 1, 0))
                    status_obj.save()
                    
            # --- AUTO CREATE TASK FROM RECEPTION TOGGLE ---
            # Reception tích "checkout" => phòng trống cần dọn
            # Reception tích "stay"     => phòng đang ở cần dọn
            if field in ("checkout", "stay"):
                # Chỉ tạo khi chuyển từ False -> True và chưa có task
                if new_value and not control.cleaning_task:

                    room_name = control.room.room  # ví dụ "101"
                    # Mặc định group housekeeping cho cleaning rooms
                    hk_group = Group.objects.filter(name__iexact="housekeeping").first()
                    # TaskType theo toggle
                    tt_name = "Cleaning vacant rooms" if field == "checkout" else "Cleaning occupied rooms"
                    task_type = TaskType.objects.filter(name__iexact=tt_name).first()

                    # Area: lấy theo location của phòng nếu map sẵn, fallback theo tên
                    area = None
                    lp = None
                    if control.room:
                        lp = control.room.location_point or (control.room.location.location_point if control.room.location else None)

                    # Ưu tiên TaskArea theo LP
                    area_qs = TaskArea.objects.all()
                    if control.room and control.room.location and control.room.location.name:
                        area_qs = area_qs.filter(name__iexact=control.room.location.name)
                    if lp:
                        area_qs = area_qs.filter(location_point=lp)
                    area = area_qs.first() or (TaskArea.objects.filter(location_point=lp).first() if lp else TaskArea.objects.first())

                    if hk_group and task_type and area:
                        local_tz = pytz.timezone(settings.TIME_ZONE)
                        start_local = local_tz.localize(datetime.combine(date, time.min))

                        parent = create_parent_and_subtasks(
                            title=room_name,
                            group=hk_group,
                            task_type=task_type,
                            area=area,
                            user=request.user,
                            location_point=lp or area.location_point,
                            start_at=start_local,
                        )
                        control.cleaning_task = parent
                        control.save(update_fields=["cleaning_task"])
                    
            if field == "already_checkout":
                try:
                    user_obj = User.objects.get(id=control.user_id)
                    if new_value:  # Được chọn
                        payload = {
                            "head": "Room Checkout",
                            "body": f"Room {control.room.room} has been checked out",
                            "icon": "https://jesshotel.eu/erp/static/assets/img/jess-favicon.ico",
                            "url": f"/erp/information/cleaning-control/?date={date.strftime('%Y-%m-%d')}"
                        }
                    else:  # Bỏ chọn
                        payload = {
                            "head": "Room Checkout Removed",
                            "body": f"Room {control.room.room} is not ready for checkout",
                            "icon": "https://jesshotel.eu/erp/static/assets/img/jess-favicon.ico",
                            "url": f"/erp/information/cleaning-control/?date={date.strftime('%Y-%m-%d')}"
                        }
                    send_user_notification(user=user_obj, payload=payload, ttl=1000)
                except User.DoesNotExist:
                    return JsonResponse({"success": False, "error": "User not found"})
            
        elif field == "note_1":
            control.note_1 = value
            try:
                user_obj = User.objects.get(id=control.user_id)
                payload = {
                    "head": "Cleaning Control Note Updated",
                    "body": f"Note: Room {control.room.room} status updated to {value}",
                    "icon": "https://jesshotel.eu/erp/static/assets/img/jess-favicon.ico",
                    "url": f"/erp/information/cleaning-control/?date={date.strftime('%Y-%m-%d')}"
                }
                send_user_notification(user=user_obj, payload=payload, ttl=1000)
            except User.DoesNotExist:
                return JsonResponse({"success": False, "error": "User not found"})

        elif field == "note_2":
            control.note_2 = value
            try:
                user_obj = User.objects.get(id=control.user_id)
                payload = {
                    "head": "Cleaning Control Note Updated",
                    "body": f"Note: Room {control.room.room} status updated to {value}",
                    "icon": "https://jesshotel.eu/erp/static/assets/img/jess-favicon.ico",
                    "url": f"/erp/information/cleaning-control/?date={date.strftime('%Y-%m-%d')}"
                }
                send_user_notification(user=user_obj, payload=payload, ttl=1000)
            except User.DoesNotExist:
                return JsonResponse({"success": False, "error": "User not found"})

        control.updated_by = request.user
        control.save()
        log_event(request.user, 'Edit Cleaning Control', control, request=request)
        return JsonResponse({"success": True})

@login_required
@csrf_exempt
def hotel_status_list(request):
    date_str = request.GET.get("date")
    if not date_str:
        return JsonResponse({"success": False, "error": "Missing date"})

    date_obj = datetime.strptime(date_str, "%Y-%m-%d").date()
    hotels = AreaClean.objects.filter(is_active=True)
    hotel_status = []
    for hotel in hotels:
        status_obj, _ = HotelRoomStatus.objects.get_or_create(hotel=hotel, date=date_obj)
        hotel_status.append({
            "hotel_id": hotel.id,
            "name": hotel.name,
            "checkin": status_obj.checkin,
            "checkout": status_obj.checkout,
            "stay": status_obj.stay,
            "description": status_obj.description or "",
        })

    return JsonResponse({"success": True, "data": hotel_status})

@login_required
def fetch_user_stats(request):
    selected_date = request.GET.get("date")
    if not selected_date:
        selected_date = timezone.now().date().strftime('%Y-%m-%d')
    else:
        selected_date = selected_date[:10]

    date_obj = datetime.strptime(selected_date, "%Y-%m-%d").date()
    today = timezone.localdate()

    # Logic lấy user_stats như cleaning_control_view
    rooms = RoomClean.objects.order_by("room")
    controls = {c.room_id: c for c in CleaningControl.objects.filter(date=date_obj)}
    data = []
    for room in rooms:
        control = controls.get(room.id) or CleaningControl.objects.create(date=date_obj, room=room)
        data.append({
            "room_id": room.id,
            "room": room.room,
            "checkin": control.checkin,
            "checkout": control.checkout,
            "stay": control.stay,
            "guest_checkin": control.guest_checkin or "",
            "already_checkout": control.already_checkout,
            "note_1": control.note_1 or "",
            "note_2": control.note_2 or "",
            "user_id": control.user_id,
        })

    # Build user_stats
    user_stats = defaultdict(lambda: {
        "name": "",
        "total_rooms": 0,
        "total_checkout": 0,
        "total_stay": 0,
        "minutes_checkout": 0,
        "minutes_stay": 0,
    })
    users = User.objects.filter(is_active=True).order_by('name')
    for item in data:
        uid = item["user_id"]
        if not uid:
            continue
        user_stats[uid]["name"] = next((u.name for u in users if u.id == uid), "")
        room_obj = RoomClean.objects.get(id=item["room_id"])
        if item["checkout"]:
            user_stats[uid]["total_checkout"] += 1
            user_stats[uid]["minutes_checkout"] += room_obj.time_clean_checkout or 0
        if item["stay"]:
            user_stats[uid]["total_stay"] += 1
            user_stats[uid]["minutes_stay"] += room_obj.time_clean_stay or 0
        user_stats[uid]["total_rooms"] += 1

    # Convert to normal dict
    user_stats = dict(user_stats)
    return JsonResponse({"success": True, "user_stats": user_stats})

@csrf_exempt
@login_required
@require_POST
def cleaning_send_alert(request):
    try:
        payload = json.loads(request.body or "{}")
        date_str = (payload.get("date") or "")[:10]
        note = (payload.get("note") or "").strip()

        if not date_str:
            return JsonResponse({"success": False, "error": "Missing date"})

        date_obj = datetime.strptime(date_str, "%Y-%m-%d").date()

        # Chỉ cho phép Reception, Manager, hoặc Superuser gửi
        group_roles = [g.name.lower() for g in request.user.employee.groups.all()]
        is_reception = 'reception' in group_roles
        if not (request.user.is_superuser or request.user.is_manager or is_reception):
            return JsonResponse({"success": False, "error": "Permission denied"}, status=403)

        # Lấy danh sách Manager thuộc nhóm Housekeeping
        managers = User.objects.filter(
            is_active=True,
            is_manager=True,
            employee__groups__name__iexact="housekeeping",
        ).distinct()

        if not managers.exists():
            return JsonResponse({"success": False, "error": "No Housekeeping manager found"})

        head = "Reception alert"
        body = f"Reception update for {date_obj.strftime('%d/%m/%Y')}"
        if note:
            body += f": {note}"

        target_url = f"/erp/information/cleaning-control/?date={date_obj.strftime('%Y-%m-%d')}"

        sent = 0
        for m in managers:
            send_user_notification(
                user=m,
                payload={
                    "head": head,
                    "body": body,
                    "icon": "https://jesshotel.eu/erp/static/assets/img/jess-favicon.ico",
                    "url": target_url,
                },
                ttl=1000
            )
            sent += 1

        log_event(request.user, 'Reception Alert Housekeeping (GLOBAL)', None, request=request)
        return JsonResponse({"success": True, "sent": sent})
    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)})

@login_required
@require_GET
def cleaning_control_list(request):
    date_str = (request.GET.get("date") or "")[:10]
    if not date_str:
        return JsonResponse({"success": False, "error": "Missing date"}, status=400)

    date_obj = datetime.strptime(date_str, "%Y-%m-%d").date()
    today = timezone.localdate()

    rooms = RoomClean.objects.order_by("room")
    controls_qs = CleaningControl.objects.filter(date=date_obj).select_related("room", "user", "cleaning_task")
    controls = {c.room_id: c for c in controls_qs}

    # Quyền xem: giống logic trong cleaning_control_view
    can_view_all = (
        request.user.is_superuser
        or request.user.is_manager
        or 'reception' in request.user.employee.groups.values_list('name', flat=True)
    )

    rows = []
    for room in rooms:
        c = controls.get(room.id)
        if not c and date_obj == today:
            # tạo auto để ngày hôm nay có đầy đủ dòng
            c = CleaningControl.objects.create(date=date_obj, room=room)

        # Nếu bị giới hạn quyền, chỉ trả về phòng của chính user
        if not can_view_all and (not c or c.user_id != request.user.id):
            continue

        pct = 0
        if c and c.cleaning_task:
            pct = int(c.cleaning_task.percent_complete or 0)

        rows.append({
            "room_id": room.id,
            "room": room.room,
            "checkin": bool(c and c.checkin),
            "checkout": bool(c and c.checkout),
            "stay": bool(c and c.stay),
            "guest_checkin": (c.guest_checkin or "") if c else "",
            "already_checkout": bool(c and c.already_checkout),
            "note_1": (c.note_1 or "") if c else "",
            "note_2": (c.note_2 or "") if c else "",
            "user_id": c.user_id if c else None,
            "user_name": (c.user.name if c and c.user else ""),
            "percent_complete": pct,
            "updated_at": (c.updated_at.isoformat() if c and c.updated_at else None),
        })

    return JsonResponse({"success": True, "date": date_str, "rows": rows})