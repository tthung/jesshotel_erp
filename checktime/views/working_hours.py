from django.shortcuts import render, redirect
from django.views.decorators.csrf import csrf_exempt
from django.utils.timezone import now, localtime, make_aware
from django.utils.dateparse import parse_datetime
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.http import HttpResponse, JsonResponse
from calendar import monthrange
from calendarapp.models import Event
from accounts.models import User
from accounts.logging_utils import log_event
from checktime.models import CheckTime
from itertools import groupby
from datetime import datetime, timedelta
import csv
import traceback


@login_required
def working_hours(request):
    try:
        month_from = request.GET.get("month_from")
        if month_from:
            try:
                y_str, m_str = month_from.split("-")
                year = int(y_str)
                month = int(m_str)
            except Exception:
                year = now().year
                month = now().month
                month_from = f"{year:04d}-{month:02d}"
        else:
            year = now().year
            month = now().month
            month_from = f"{year:04d}-{month:02d}"

        selected_user = request.GET.get("user", None)
        group_filter = request.GET.get("group", "")

        user_roles = request.user.employee.roles.values_list('name', flat=True)

        if request.user.is_superuser or 'admin' in user_roles:
            if group_filter:
                users = User.objects.filter(employee__groups__name=group_filter, is_active=True).distinct().order_by('name')
            else:
                users = User.objects.filter(is_active=True).order_by('name')
        elif request.user.is_manager or 'manager' in user_roles:
            user_groups = request.user.employee.groups.all()
            if group_filter:
                users = User.objects.filter(employee__groups__name=group_filter, employee__groups__in=user_groups, is_active=True).distinct().order_by('name')
            else:
                users = User.objects.filter(employee__groups__in=user_groups, is_active=True).distinct().order_by('name')
        else:
            users = User.objects.filter(id=request.user.id).order_by('name')

        if not selected_user:
            selected_user = str(request.user.id)

        checktimes = CheckTime.objects.filter(active=True)

        if selected_user != "all":
            checktimes = checktimes.filter(user_id=selected_user)
        elif group_filter:
            checktimes = checktimes.filter(user__in=users)
        elif not (request.user.is_superuser or 'admin' in user_roles):
            checktimes = checktimes.filter(user=request.user)

        start_of_month = make_aware(datetime(year, month, 1))
        end_day = monthrange(year, month)[1]
        end_of_month = make_aware(datetime(year, month, end_day, 23, 59, 59))
        checktimes = checktimes.filter(datetime__range=(start_of_month, end_of_month)).order_by("user", "datetime")

        result = []
        total_work_hours = timedelta()
        pending_checkins = {}

        for user_id, user_group in groupby(checktimes, key=lambda x: x.user):
            user_group = sorted(list(user_group), key=lambda r: r.datetime)
            for record in user_group:
                current_time = localtime(record.datetime)
                event = record.event

                shift_name = event.title if event else "No shift"
                shift_start = localtime(event.start).strftime('%H:%M:%S') if event else "None"
                shift_end = localtime(event.end).strftime('%H:%M:%S') if event else "None"

                if record.is_check == "checkin":
                    if user_id in pending_checkins:
                        pending = pending_checkins[user_id]
                        result.append({
                            "user": pending["name"],
                            "date": pending["checkin"].date(),
                            "shift": pending["shift_name"],
                            "start": pending["shift_start"],
                            "end": pending["shift_end"],
                            "checkin": pending["checkin"].time().strftime('%H:%M:%S'),
                            "checkout": "None check-out",
                            "adding": "0",
                            "work_hours": "None",
                            "note": pending["note"],
                        })
                    pending_checkins[user_id] = {
                        "name": record.user.name,
                        "checkin": current_time,
                        "shift_name": shift_name,
                        "shift_start": shift_start,
                        "shift_end": shift_end,
                        "status": record.status,
                        "event": event,
                        "adding": timedelta(),
                        "note": record.note,
                    }

                elif record.is_check == "checkout":
                    if user_id in pending_checkins:
                        pending = pending_checkins[user_id]
                        checkin = pending["checkin"]
                        checkout = current_time

                        # BƯỚC 1: Normalize checkout
                        if checkout < checkin:
                            checkout += timedelta(days=1)

                        event = pending["event"]
                        shift_name = pending["shift_name"]
                        shift_start = pending["shift_start"]
                        shift_end = pending["shift_end"]

                        split_into_two_rows = False

                        # BƯỚC 2: Kiểm tra tách dòng (fix cho ca tối checkout muộn <= 5h không tách)
                        if checkin.date() != checkout.date():
                            if event:
                                shift_start_dt = localtime(event.start)
                                shift_end_dt = localtime(event.end)

                                is_night_shift = event.start.date() != event.end.date()
                                allowed_lag = timedelta(hours=5)

                                if not is_night_shift:
                                    if checkout > shift_end_dt + allowed_lag:
                                        # Ca thường và checkout quá trễ => tách dòng
                                        split_into_two_rows = True
                                    else:
                                        # Ca thường, checkout sang ngày khác nhưng trong phạm vi cho phép => KHÔNG tách dòng
                                        split_into_two_rows = False
                                else:
                                    # Ca đêm => không tách dòng
                                    split_into_two_rows = False
                            else:
                                # Không có event => không thể xác định shift => tách dòng
                                split_into_two_rows = True

                        # BƯỚC 3: Nếu cần tách dòng
                        if split_into_two_rows:
                            result.append({
                                "user": pending["name"],
                                "date": checkin.date(),
                                "shift": shift_name,
                                "start": shift_start,
                                "end": shift_end,
                                "checkin": checkin.time().strftime('%H:%M:%S'),
                                "checkout": "None check-out",
                                "adding": "0",
                                "work_hours": "None",
                                "note": "",
                            })

                            result.append({
                                "user": record.user.name if record.user else "Unknown",
                                "date": checkout.date(),
                                "shift": shift_name,
                                "start": shift_start,
                                "end": shift_end,
                                "checkin": "None check-in",
                                "checkout": checkout.time().strftime('%H:%M:%S'),
                                "adding": "0",
                                "work_hours": "None",
                                "note": "",
                            })

                            del pending_checkins[user_id]

                        checkin_status = pending["status"]
                        checkout_status = record.status

                        checkin_str = checkin.time().strftime('%H:%M:%S')
                        checkout_str = checkout.time().strftime('%H:%M:%S')

                        # Xử lý status cho checkin và checkout
                        checkin_tags = set()
                        checkout_tags = set()

                        checkin_parts = [s.strip() for s in checkin_status.lower().split('-')]
                        checkout_parts = [s.strip() for s in checkout_status.lower().split('-')]

                        checkin_note = f"Checkin: {pending['note']}" if pending.get("note") else ""
                        checkout_note = f"Checkout: {record.note}" if record.note else ""
                        note = f"{checkin_note}\n{checkout_note}".strip()

                        if 'no shift' in checkin_parts and 'wrong location' in checkin_parts:
                            checkin_tags.add("No shift - wrong location")
                        elif 'no shift' in checkin_parts:
                            checkin_tags.add("No shift")
                        elif 'wrong location' in checkin_parts:
                            checkin_tags.add("Wrong location")
                        if 'waiting to approve' in checkin_status:
                            checkin_tags.add("Waiting to approve")

                        if 'no shift' in checkout_parts and 'wrong location' in checkout_parts:
                            checkout_tags.add("No shift - Wrong location")
                        elif 'no shift' in checkout_parts:
                            checkout_tags.add("No shift")
                        elif 'wrong location' in checkout_parts:
                            checkout_tags.add("Wrong location")
                        if 'waiting to approve' in checkout_status:
                            checkout_tags.add("Waiting to approve")

                        checkin_str += f" ({' - '.join(checkin_tags)})" if checkin_tags else ""
                        checkout_str += f" ({' - '.join(checkout_tags)})" if checkout_tags else ""

                        if checkin_status == "waiting to approve" or checkout_status == "waiting to approve":
                            work_hours = "Waiting to approve"
                            adding_str = "0"
                        elif checkin_status == "wrong location" or checkout_status == "wrong location":
                            work_hours = "Wrong location"
                            adding_str = "0"
                        elif checkin_status == "no shift" or checkout_status == "no shift":
                            work_hours = "None"
                            adding_str = "0"
                        elif "no shift - wrong location" in checkin_status or "no shift - wrong location" in checkout_status:
                            work_hours = "No shift - Wrong location"
                            adding_str = "0"
                        elif "waiting to approve - wrong location" in checkout_status:
                            work_hours = "Waiting to approve - Wrong location"
                            adding_str = "0"
                        else:
                            if not event or pending["shift_name"] == "No shift":
                                work_hours = "None"
                                adding_str = "0"
                            else:
                                shift_start_dt = localtime(event.start)
                                shift_end_dt = localtime(event.end)
                                adding = timedelta()

                                if checkin < shift_start_dt - timedelta(minutes=30):
                                    adding += shift_start_dt - checkin
                                if checkout > shift_end_dt + timedelta(minutes=30):
                                    adding += checkout - shift_end_dt

                                actual_start = shift_start_dt if checkin <= shift_start_dt else checkin
                                actual_end = shift_end_dt if checkout >= shift_end_dt else checkout
                                total_work = actual_end - actual_start + adding
                                total_work_hours += total_work

                                adding_str = f"{int(adding.total_seconds() // 60)} minutes" if adding else "0"
                                work_hours = f"{total_work.total_seconds() // 3600:02.0f}:{(total_work.total_seconds() % 3600) // 60:02.0f}"

                        # Chỉ thêm bản ghi này nếu không bị tách ra làm 2 dòng ở trên
                        if not split_into_two_rows:
                            result.append({
                                "user": pending["name"],
                                "date": checkin.date(),
                                "shift": shift_name,
                                "start": shift_start,
                                "end": shift_end,
                                "checkin": checkin_str,
                                "checkout": f"{checkout_str} ({checkout.date().strftime('%d/%m/%Y')})" if checkout.date() != checkin.date() else checkout_str,
                                "adding": adding_str,
                                "work_hours": work_hours,
                                "note": note,
                            })
                        if user_id in pending_checkins:
                            del pending_checkins[user_id]
                    else:
                        result.append({
                            "user": record.user.name if record.user else "Unknown",
                            "date": current_time.date(),
                            "shift": shift_name,
                            "start": shift_start,
                            "end": shift_end,
                            "checkin": "None check-in",
                            "checkout": current_time.time().strftime('%H:%M:%S'),
                            "adding": "0",
                            "work_hours": "None",
                            "note": record.note,
                        })

        for user_id, data in pending_checkins.items():
            checkin_time_str = data["checkin"].time().strftime('%H:%M:%S')
            status = data["status"]
            checkin_display = checkin_time_str

            checkin_tags = set()
            status_parts = [s.strip() for s in status.lower().split('-')]

            if 'no shift' in status_parts and 'wrong location' in status_parts:
                checkin_tags.add("No shift - wrong location")
            elif 'no shift' in status_parts:
                checkin_tags.add("No shift")
            elif 'wrong location' in status_parts:
                checkin_tags.add("Wrong location")
            if 'waiting to approve' in status:
                checkin_tags.add("Waiting to approve")

            checkin_display += f" ({' - '.join(checkin_tags)})" if checkin_tags else ""

            if "waiting to approve" in status:
                work_hours = "Waiting to approve"
            elif "no shift" in status:
                work_hours = "None"
            elif "wrong location" in status:
                work_hours = "Wrong location"
            elif "no shift - wrong location" in status:
                work_hours = "No shift - Wrong location"
            else:
                work_hours = "None"

            result.append({
                "user": data["name"],
                "date": data["checkin"].date(),
                "shift": data["shift_name"],
                "start": data["shift_start"],
                "end": data["shift_end"],
                "checkin": checkin_display,
                "checkout": "None check-out",
                "adding": "0",
                "work_hours": work_hours,
                "note": data["note"],
            })

        result.sort(key=lambda x: (x["user"], x["date"]))
        sum_work_hours = f"{total_work_hours.total_seconds() // 3600:.0f}:{(total_work_hours.total_seconds() % 3600) // 60:.0f}"

        if request.GET.get("export") == "1":
            response = HttpResponse(content_type="text/csv")
            filename = f"working_hours_{month_from}.csv"
            response["Content-Disposition"] = f'attachment; filename="{filename}"'
            writer = csv.writer(response)
            writer.writerow(["User", "Date", "Shift", "Start", "End", "Checkin", "Checkout", "Adding", "Total Hours", "Note"])
            for record in result:
                writer.writerow([
                    record["user"],
                    record["date"].strftime('%d/%m/%Y'),
                    record["shift"],
                    record["start"],
                    record["end"],
                    record["checkin"],
                    record["checkout"],
                    record["adding"],
                    record["work_hours"],
                    record["note"],
                ])
            return response

        return render(request, "checktime/working_hours.html", {
            "result": result,
            "month_from": month_from,
            "users": users,
            "selected_user": selected_user,
            "sum_work_hours": sum_work_hours,
            "groups": Group.objects.all(),
            "group_filter": group_filter,
            "parent": "pages",
            "segment": "working_hours"
        })
    except Exception as e:
        print("❌ An error occurred in working_hours:", e)
        print(traceback.format_exc())
        return HttpResponse("An internal error occurred. See log for details.", status=500)

def get_user_events(request):
    user_id = request.GET.get("user_id")
    
    if not user_id.isdigit():
        return JsonResponse([], safe=False)

    user_id = int(user_id)

    month_from = (request.GET.get("month_from") or "").strip()
    if month_from:
        try:
            y_str, m_str = month_from.split("-")
            year = int(y_str)
            month = int(m_str)
        except Exception:
            return JsonResponse({"error": "Invalid month_from format. Expect YYYY-MM."}, status=400)
    else:
        try:
            month = int(request.GET.get("month", now().month))
            year = int(request.GET.get("year", now().year))
        except Exception:
            year = now().year
            month = now().month

    if not (1 <= month <= 12):
        return JsonResponse({"error": "Invalid month value (1-12)."}, status=400)

    start = make_aware(datetime(year, month, 1))
    end_day = monthrange(year, month)[1]
    end = make_aware(datetime(year, month, end_day, 23, 59, 59))

    events = (
        Event.objects.filter(
            is_active=True,
            is_deleted=False,
            participants__user_id=user_id,
            start__range=(start, end),
        )
        .distinct()
    )

    data = [
        {
            "id": e.id,
            "title": e.title,
            "start": localtime(e.start).strftime("%Y-%m-%d %H:%M"),
            "end": localtime(e.end).strftime("%Y-%m-%d %H:%M"),
        }
        for e in events
    ]
    return JsonResponse(data, safe=False)


def parse_date_and_time(date_str, time_str): 
    try: 
        return make_aware(datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")) 
    except Exception: 
        return None

@csrf_exempt
@login_required
def add_checktime(request):
    if request.method == "POST":
        user_id = request.POST.get("user_id")
        
        if not user_id.isdigit():
            messages.error(request, "Please select an employee.")
            return redirect("checktime:working_hours")
        
        user = User.objects.get(id=int(user_id))

        if 'checkin' in request.POST:
            checkin_event = Event.objects.get(id=request.POST.get("checkin_event_id"))
            checkin_date = checkin_event.start.date().strftime("%Y-%m-%d")
            checkin_time = request.POST.get("checkin_time_only")
            dt = parse_date_and_time(checkin_date, checkin_time)
            if dt:
                ct = CheckTime.objects.create(
                    user=user,
                    event=checkin_event,
                    is_check="checkin",
                    status="success",
                    active=True,
                    name=user.name,
                    datetime=dt,
                    note=f"{request.user.name} add checkin"
                )
                log = log_event(request.user, "Add manual checkin", ct, request)
                ct.log = log
                ct.save(update_fields=["log"])

        if 'checkout' in request.POST:
            checkout_event = Event.objects.get(id=request.POST.get("checkout_event_id"))
            checkout_date = checkout_event.end.date().strftime("%Y-%m-%d")
            checkout_time = request.POST.get("checkout_time_only")
            dt = parse_date_and_time(checkout_date, checkout_time)
            if dt:
                ct = CheckTime.objects.create(
                    user=user,
                    event=checkout_event,
                    is_check="checkout",
                    status="success",
                    active=True,
                    name=user.name,
                    datetime=dt,
                    note=f"{request.user.name} add checkout"
                )
                log = log_event(request.user, "Add manual checkout", ct, request)
                ct.log = log
                ct.save(update_fields=["log"])

    return redirect("checktime:working_hours")