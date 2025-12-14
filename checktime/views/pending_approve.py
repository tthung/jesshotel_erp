from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.views.decorators.http import require_http_methods
from django.utils.timezone import now
from eventcalendar.decorators import role_or_role_required
from accounts.logging_utils import log_event
from accounts.models import User
from ssoegw.models import Employee
from checktime.models import CheckTime
import logging

logger = logging.getLogger(__name__)

def get_adding_minutes(record):
    if not record.event:
        return 0

    if record.is_check == "checkin":
        delta = record.event.start - record.datetime
        if delta.total_seconds() > 1800:
            return int(delta.total_seconds() // 60)
        return 0

    if record.is_check == "checkout":
        delta = record.datetime - record.event.end
        if delta.total_seconds() > 1800:
            return int(delta.total_seconds() // 60)
        return 0

    return 0

@login_required
@role_or_role_required(['admin', 'manager'])
def pending_approve(request):
    user = request.user
    
    status_filter = Q(status="waiting to approve") | Q(status="waiting to approve - wrong location") | Q(status="wrong location")

    # Nếu là admin: thấy tất cả
    if user.is_superuser or user.is_staff:
        pending_checktimes = CheckTime.objects.filter(status_filter, active=True)

    # Nếu là manager: chỉ thấy nhân viên cùng group
    elif user.is_manager:
        try:
            # Lấy tất cả group mà manager này thuộc về
            manager_groups = user.employee.groups.all()
            # Lấy tất cả user thuộc các group đó
            employees_in_groups = User.objects.filter(employee__groups__in=manager_groups, is_active=True).distinct()

            pending_checktimes = CheckTime.objects.filter(
                status_filter,
                active=True,
                user__in=employees_in_groups
            )
        except Employee.DoesNotExist:
            pending_checktimes = CheckTime.objects.none()
    else:
        pending_checktimes = CheckTime.objects.none()
        
    for item in pending_checktimes:
        item.adding_time = get_adding_minutes(item)
    
    return render(request, "checktime/pending_approve.html", {
        "pending_checktimes": pending_checktimes,
        "parent": "pages",
        "segment": "pending_approve"
    })

@login_required
@require_http_methods(["POST"])
@role_or_role_required(['admin', 'manager'])
def action_approve(request):
    checktime_id = request.POST.get("checktime_id")
    action = request.POST.get("action")

    checktime = get_object_or_404(
        CheckTime,
        id=checktime_id,
        active=True,
        status__in=["waiting to approve", "waiting to approve - wrong location", "wrong location"]
    )

    if action == "approve":
        checktime.status = "success"
        note = request.POST.get("note", "").strip()
        if note:
            checktime.note = f"{note} (Approve)"
        checktime.save()
        messages.success(request, f"{checktime.user} approved at {checktime.datetime}")
    elif action == "disapprove":
        checktime.status = "success"
        if checktime.is_check == "checkin":
            checktime.datetime = checktime.event.start if checktime.event else now()
        else:
            checktime.datetime = checktime.event.end if checktime.event else now()
        note = request.POST.get("note", "").strip()
        if note:
            checktime.note = f"{note} (Disapprove)"
        checktime.save()
        messages.warning(request, f"{checktime.user} disapproved, set to {checktime.datetime}")
    else:
        messages.error(request, "Invalid action")
        
    log_event(request.user, action, checktime, request)

    return redirect("checktime:pending_approve")

