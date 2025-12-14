from django.shortcuts import render, redirect
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.contrib import messages
from accounts.models import EventLog
from calendarapp.models import LocationIdentify, Event
from calendarapp.utils import sync_calendar_events
from checktime.models import CheckTime
from accounts.network_info import get_router_info
from datetime import timedelta
import pytz
import logging

logger = logging.getLogger(__name__)

@login_required
def checkin_view(request):
    if not request.user.is_authenticated:
        return redirect(f"{reverse('ssoegw:signin')}?next={request.path}")

    action = "Check-In"
    router_info = get_router_info(request)
    client_ip = router_info.get("client_ip")
    user_timezone = pytz.timezone(settings.TIME_ZONE)
    user_now = timezone.now().astimezone(user_timezone)

    # Đồng bộ sự kiện trước khi kiểm tra
    username = request.user.username
    password = settings.EGROUPWARE_CREDENTIALS.get('password')
    sync_calendar_events(username, password)

    start_of_day = user_now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_of_day = user_now.replace(hour=23, minute=59, second=59, microsecond=999999)

    current_event = Event.objects.filter(
        start__gte=start_of_day,
        start__lte=end_of_day,
        is_active=True,
        is_deleted=False,
        participants__email=request.user.email
    ).order_by("start").first()

    # Nếu có event → kiểm tra đã checkin chưa
    if current_event:
        has_checkin = CheckTime.objects.filter(
            user=request.user,
            is_check="checkin",
            event=current_event,
            active=True,
        ).exists()
        if has_checkin:
            messages.error(request, "You have already checked in for this shift.")
            return render(request, "checktime/success.html")
    else:
        start_of_day = user_now.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = user_now.replace(hour=23, minute=59, second=59, microsecond=999999)

        has_checkin_no_shift = CheckTime.objects.filter(
            user=request.user,
            is_check="checkin",
            active=True,
            event=None,
            datetime__gte=start_of_day,
            datetime__lte=end_of_day
        ).exists()

        if has_checkin_no_shift:
            messages.error(request, "You have already checked in today (without shift).")
            return render(request, "checktime/success.html")

    # Xác định vị trí
    try:
        location = LocationIdentify.objects.get(client_ip=client_ip)
        is_location_valid = True
    except LocationIdentify.DoesNotExist:
        location = None
        is_location_valid = False

    # Xác định status
    if current_event:
        if user_now < current_event.start - timedelta(minutes=30):
            if not is_location_valid:
                status = "waiting to approve - wrong location"
            else:
                status = "waiting to approve"
        else:
            if not is_location_valid:
                status = "wrong location"
            else:
                status = "success"
    else:
        if not is_location_valid:
            status = "no shift - wrong location"
        else:
            status = "no shift"

    active = True

    # Ghi log
    log_status = f"{action} - {status}"
    event_log = EventLog.objects.create(
        user=request.user,
        full_name=request.user.name,
        action=action,
        action_data=log_status,
        location=location,
        client_ip=client_ip,
        ssid=router_info.get("ssid"),
        bssid=router_info.get("bssid"),
        ip_address=router_info.get("ip_address"),
        default_gateway=router_info.get("gateway_ip"),
        datetime=user_now,
    )

    # Ghi check-in
    CheckTime.objects.create(
        log=event_log,
        user=request.user,
        event=current_event,
        name=request.user.name,
        is_check="checkin",
        status=status,
        datetime=user_now,
        active=active
    )

    messages.success(request, f"You have checked in with status: {status}")
    return render(request, "checktime/success.html", {
        "action": action,
        "status": status,
        "event_log": event_log
    })

@login_required
def checkout_view(request):
    if not request.user.is_authenticated:
        return redirect(f"{reverse('ssoegw:signin')}?next={request.path}")

    action = "Check-Out"
    router_info = get_router_info(request)
    client_ip = router_info.get("client_ip")
    user_timezone = pytz.timezone(settings.TIME_ZONE)
    user_now = timezone.now().astimezone(user_timezone)

    start_of_day = user_now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_of_day = user_now.replace(hour=23, minute=59, second=59, microsecond=999999)

    latest_checkin = None

    # Ưu tiên: Checkin trong ngày và có event
    latest_checkin = CheckTime.objects.filter(
        user=request.user,
        is_check="checkin",
        active=True,
        datetime__gte=start_of_day,
        datetime__lte=end_of_day,
        event__isnull=False
    ).order_by("-datetime").first()

    # Nếu không có, thử lấy checkin không có event trong ngày
    if not latest_checkin:
        latest_checkin = CheckTime.objects.filter(
            user=request.user,
            is_check="checkin",
            active=True,
            datetime__gte=start_of_day,
            datetime__lte=end_of_day,
            event__isnull=True
        ).order_by("-datetime").first()

    # Nếu vẫn không có, tìm checkin không event trong vòng 12 tiếng gần nhất
    if not latest_checkin:
        twelve_hours_ago = user_now - timedelta(hours=12)
        latest_checkin = CheckTime.objects.filter(
            user=request.user,
            is_check="checkin",
            active=True,
            datetime__gte=twelve_hours_ago,
            datetime__lte=user_now,
            event__isnull=True
        ).order_by("-datetime").first()

    # Nếu vẫn không có, kiểm tra các ca đêm (có event)
    if not latest_checkin:
        late_checkin = CheckTime.objects.filter(
            user=request.user,
            is_check="checkin",
            active=True,
            event__isnull=False
        ).order_by("-datetime").first()
        if late_checkin:
            latest_checkin = late_checkin

    if not latest_checkin:
        messages.error(request, "You haven't checked in yet!")
        return render(request, "checktime/success.html")

    current_event = latest_checkin.event

    # Đã checkout chưa?
    has_checkout = CheckTime.objects.filter(
        user=request.user,
        is_check="checkout",
        active=True,
        event=current_event,
        datetime__gte=latest_checkin.datetime
    ).exists()

    if has_checkout:
        messages.error(request, "You have already checked out for this shift.")
        return render(request, "checktime/success.html")

    # Xác định vị trí
    try:
        location = LocationIdentify.objects.get(client_ip=client_ip)
        is_location_valid = True
    except LocationIdentify.DoesNotExist:
        location = None
        is_location_valid = False

    # Xác định status
    if current_event is None:
        status = "no shift - wrong location" if not is_location_valid else "no shift"
    else:
        if user_now > current_event.end + timedelta(minutes=30) and not getattr(request.user, 'is_manager', False):
            status = "waiting to approve - wrong location" if not is_location_valid else "waiting to approve"
            messages.warning(request, "Late checkout! Waiting for manager approval.")
        else:
            status = "wrong location" if not is_location_valid else "success"

    # Ghi log
    log_status = f"{action} - {status}"
    event_log = EventLog.objects.create(
        user=request.user,
        full_name=request.user.name,
        action=action,
        action_data=log_status,
        location=location,
        client_ip=client_ip,
        ssid=router_info.get("ssid"),
        bssid=router_info.get("bssid"),
        ip_address=router_info.get("ip_address"),
        default_gateway=router_info.get("gateway_ip"),
        datetime=user_now,
    )

    # Ghi check-out
    CheckTime.objects.create(
        log=event_log,
        user=request.user,
        event=current_event,
        name=request.user.name,
        is_check="checkout",
        status=status,
        datetime=user_now,
        active=True
    )

    messages.success(request, f"You have checked out with status: {status}")
    return render(request, "checktime/success.html", {
        "action": action,
        "status": status,
        "event_log": event_log
    })