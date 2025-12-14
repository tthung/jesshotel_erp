# other_views.py
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views import generic
from django.utils.safestring import mark_safe
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q
from django.conf import settings
from django.contrib import messages
from django.utils.timezone import now, timedelta, is_naive, make_aware
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from datetime import timedelta, datetime, date
from eventcalendar.decorators import role_or_role_required
from accounts.models import User
from accounts.logging_utils import log_event
from calendarapp.models import EventMember, Event, CalendarParticipant
from calendarapp.utils import Calendar, sync_calendar_events
from calendarapp.forms import EventForm, FilterUserGroupForm
from checktime.models import CheckTime
import requests
import pytz
import calendar
import isodate
import re

def get_date(req_day):
    if req_day:
        year, month = (int(x) for x in req_day.split("-"))
        return date(year, month, day=1)
    return datetime.today()


def prev_month(d):
    first = d.replace(day=1)
    prev_month = first - timedelta(days=1)
    month = "month=" + str(prev_month.year) + "-" + str(prev_month.month)
    return month


def next_month(d):
    days_in_month = calendar.monthrange(d.year, d.month)[1]
    last = d.replace(day=days_in_month)
    next_month = last + timedelta(days=1)
    month = "month=" + str(next_month.year) + "-" + str(next_month.month)
    return month

class CalendarView(LoginRequiredMixin, generic.ListView):
    login_url = "ssoegw:login"
    model = Event
    template_name = "calendar.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        d = get_date(self.request.GET.get("month", None))
        cal = Calendar(d.year, d.month)
        html_cal = cal.formatmonth(withyear=True)
        context["calendar"] = mark_safe(html_cal)
        context["prev_month"] = prev_month(d)
        context["next_month"] = next_month(d)
        return context

def post_calendar_to_egroupware(username, password, payload):
    url_egroupware = settings.EGROUPWARE_API_URL
    url = f'{url_egroupware}{username}/calendar/'
    headers = {
        'Accept': 'application/pretty+json',
        'Content-Type': 'application/json',
        "Prefer": "return=representation",
    }
    print (f"Headers: {headers}")

    try:
        response = requests.post(url, headers=headers, json=payload, auth=(username, password))
        print(f"Request Payload: {payload}")
        print(f"Response Status Code: {response.status_code}")
        print(f"Response Headers: {response.headers}")
        print(f"Response Content: {response.text.strip()}")

        if response.status_code == 201:
            location_header = response.headers.get('Location')
            if location_header:
                uid = location_header.split('/')[-1]
                return {"uid": uid}  # Trả về UID
            else:
                raise Exception("Empty response and no Location header")
        else:
            raise Exception(f"API Error: {response.status_code} - {response.text}")
    except requests.RequestException as e:
        raise Exception(f"Error connecting to EGroupware: {str(e)}")
    
def get_visible_events_for_user(user):
    user_groups = (
        user.employee.groups.values_list('name', flat=True)
        if hasattr(user, 'employee') else []
    )

    if user.is_superuser:
        return Event.objects.get_all_events()
    elif user.is_manager:
        group_emails = User.objects.filter(
            employee__groups__name__in=user_groups,
            is_active=True
        ).values_list('email', flat=True)

        return Event.objects.filter(
            (Q(participants__email__in=group_emails) |
             Q(participants__email=user.email)) &
            Q(is_active=True, is_deleted=False)
        ).distinct()
    else:
        return Event.objects.filter(
            Q(participants__email=user.email) &
            Q(is_active=True, is_deleted=False)
        ).distinct()

@login_required(login_url="signup")
def event_details(request, event_id):
    event = Event.objects.get(id=event_id)
    eventmember = EventMember.objects.filter(event=event)
    context = {"event": event, "eventmember": eventmember}
    return render(request, "event-details.html", context)

class EventMemberDeleteView(generic.DeleteView):
    model = EventMember
    template_name = "event_delete.html"
    success_url = reverse_lazy("calendarapp:calendar")

class CalendarViewNew(LoginRequiredMixin, generic.View):
    login_url = "ssoegw:login"
    template_name = "calendarapp/calendar.html"
    form_class = EventForm

    def get(self, request, *args, **kwargs):
        form = EventForm(user=request.user)
        filter_form = FilterUserGroupForm(user=request.user)
        
        username = request.user.username
        password = settings.EGROUPWARE_CREDENTIALS.get('password')

        # Đồng bộ sự kiện
        sync_calendar_events(username, password)

        events = get_visible_events_for_user(request.user)

        event_table = []
        setting_time_zone = pytz.timezone(settings.TIME_ZONE)
        current_time = now()

        for event in events:
            start_time = event.start.astimezone(setting_time_zone) if event.start else None
            end_time = event.end.astimezone(setting_time_zone) if event.end else None
            participants = [p.name for p in event.participants.all()]

            if end_time and end_time >= current_time and request.user.email in [p.email for p in event.participants.all()]:
                event_table.append({
                    "id": event.id,
                    "title": event.title,
                    "start": start_time,
                    "end": end_time,
                    "duration": event.duration,
                })
                
        context = {
            "form": form,
            "filter_form": filter_form,
            "event_table": event_table,
            'parent': 'pages',
            'segment': 'calendar',
        }
        return render(request, self.template_name, context)

@login_required
def fetch_calendar_events(request):
    events = get_visible_events_for_user(request.user)

    # Chỉ admin/manager mới dùng filter nâng cao
    if request.user.is_superuser:
        mode = request.GET.get('mode')
        user_id = request.GET.get('user')
        group_id = request.GET.get('group')

        if mode == 'user' and user_id:
            events = events.filter(participants__user__id=user_id).distinct()
        elif mode == 'group' and group_id:
            events = events.filter(
                participants__user__employee__groups__id=group_id
            ).distinct()

    elif request.user.is_manager:
        mode = request.GET.get('mode')
        user_id = request.GET.get('user')
        group_id = request.GET.get('group')

        mgr_group_ids = []
        if hasattr(request.user, "employee") and request.user.employee:
            mgr_group_ids = list(request.user.employee.groups.values_list("id", flat=True))

        if mode == 'user' and user_id:
            # chỉ cho phép filter user thuộc group của manager
            if User.objects.filter(id=user_id, employee__groups__id__in=mgr_group_ids).exists():
                events = events.filter(participants__user__id=user_id).distinct()
            else:
                events = Event.objects.none()
        elif mode == 'group' and group_id:
            # chỉ cho phép filter group thuộc manager
            try:
                gid = int(group_id)
            except (TypeError, ValueError):
                gid = None
            if gid in mgr_group_ids:
                events = events.filter(
                    participants__user__employee__groups__id=gid
                ).distinct()
            else:
                events = Event.objects.none()
    # user thường: bỏ qua mọi tham số filter → đã bị giới hạn ở get_visible_events_for_user

    setting_time_zone = pytz.timezone(settings.TIME_ZONE)
    event_list = []
    for event in events:
        start_time = event.start.astimezone(setting_time_zone) if event.start else None
        end_time = event.end.astimezone(setting_time_zone) if event.end else None
        participants = [p.name for p in event.participants.all()]

        event_list.append({
            "id": event.id,
            "title": event.title,
            "start": start_time.strftime("%Y-%m-%dT%H:%M:%S") if start_time else None,
            "end": end_time.strftime("%Y-%m-%dT%H:%M:%S") if end_time else None,
            "duration": event.duration,
            "participants": participants,
        })

    return JsonResponse(event_list, safe=False)

def event_details_edit(request, pk):
    event = get_object_or_404(Event, pk=pk)
    if request.method == 'GET':
        start_time = event.start.strftime("%Y-%m-%d %H:%M:%S") if event.start else None
        end_time = event.end.strftime("%Y-%m-%d %H:%M:%S") if event.end else None
        participants = [{"id": p.id, "name": p.name} for p in event.participants.all()]
        data = {
            "title": event.title,
            "start": start_time,
            "end": end_time,
            "participants": [{"id": p.id, "name": p.name} for p in event.participants.all()]
        }
        return JsonResponse(data)
    # Để xử lý logic POST hoặc PUT, thêm đoạn mã ở đây.
    return JsonResponse({"error": "Invalid request method"}, status=400)

def create_calendar_on_egroupware(request, event, users):
    username = request.user.username
    password = settings.EGROUPWARE_CREDENTIALS.get('password')
    url_egroupware = settings.EGROUPWARE_API_URL
    # Đảm bảo thời gian start là datetime aware với múi giờ Europe/Warsaw
    warsaw_tz = pytz.timezone(settings.TIME_ZONE)
    start = event.start

    # Nếu thời gian là naive, chuyển đổi về UTC trước, sau đó đổi sang Warsaw
    if is_naive(start):
        start = make_aware(start, timezone=pytz.UTC)

    # Chuyển đổi thời gian từ UTC sang múi giờ Europe/Warsaw
    start_timezone = start.astimezone(warsaw_tz)
    start_iso = start_timezone.isoformat()

    # Convert duration from HH:MM:SS to ISO 8601 format
    duration_parts = event.duration.split(':')
    hours = int(duration_parts[0])
    minutes = int(duration_parts[1]) if len(duration_parts) > 1 else 0
    duration_iso = f"PT{hours}H{minutes}M" if minutes else f"PT{hours}H"

    # Xử lý danh sách participants từ form
    participants = []
    for user in users:
        participant = {
            "name": user.name,
            "email": user.email,
            "kind": "individual",
            "roles": {"optional": True},
            "participationStatus": "accepted",
        }
        participants.append(participant)

    # Chuẩn bị payload với thời gian đúng múi giờ
    payload = {
        "title": event.title,
        "start": start_iso,
        "timeZone": event.time_zone,
        "duration": duration_iso,  # Use ISO format duration
        "participants": participants,
    }
    print(f"Payload: {payload}")

    # Gửi request tới API EGroupware với `Prefer: return=representation`
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/pretty+json",
        "Prefer": "return=representation"
    }
    try:
        response = requests.post(
            f"{url_egroupware}calendar/",
            headers=headers,
            auth=(username, password),
            json=payload
        )

        # In toàn bộ response để kiểm tra
        print(f"Response Status Code: {response.status_code}")
        print(f"Response Headers: {response.headers}")
        print(f"Response Content: {response.content}")

        # Kiểm tra phản hồi từ API
        if response.status_code == 201:
            try:
                # Parse response JSON
                response_data = response.json()
                print(f"Parsed JSON Response: {response_data}")

                # Lấy UID từ phản hồi
                uid = response_data.get("uid")
                location_header = response.headers.get('Location', '')
                print(f"Location header: {location_header}")
                calendar_id_match = re.search(r'/calendar/(\d+)', location_header)
                calendar_id = int(calendar_id_match.group(1)) if calendar_id_match else None
                print(f"Extracted calendar_id: {calendar_id}")
                
                # Chuyển đổi duration từ ISO 8601 thành định dạng HH:MM:SS
                start_datetime = response_data.get("start")
                end_datetime = None
                
                if start_datetime:
                    try:
                        # Chuyển đổi từ chuỗi ISO 8601 thành đối tượng datetime
                        start_datetime = isodate.parse_datetime(start_datetime)

                        # Kiểm tra và thêm múi giờ nếu là naive datetime
                        if start_datetime.tzinfo is None:
                            start_datetime = warsaw_tz.localize(start_datetime)

                        # Chuyển đổi sang UTC trước khi lưu
                        start_datetime = start_datetime.astimezone(pytz.UTC)

                        # Xử lý thời lượng từ ISO 8601
                        if duration_iso:
                            duration = isodate.parse_duration(duration_iso)
                            if isinstance(duration, timedelta):
                                duration_seconds = int(duration.total_seconds())
                                end_datetime = start_datetime + timedelta(seconds=duration_seconds)
                            else:
                                print(f"Warning: Duration format is not timedelta for event ID {calendar_id}")
                        else:
                            print(f"Warning: No duration for event ID {calendar_id}")
                    except Exception as e:
                        print(f"Error processing datetime for event ID {calendar_id}: {e}")

                # Update event with calendar_id and uid
                event.calendar_id = calendar_id
                event.uid = uid
                event.prod_id = response_data.get("prodId")
                event.created = response_data.get("created")
                event.updated = response_data.get("updated")
                event.status = response_data.get("status")
                event.priority = response_data.get("priority")
                event.privacy = response_data.get("privacy")
                event.sequence = response_data.get("sequence")
                event.description = response_data.get("description")
                event.end = end_datetime
                event.save()

                print(f"Event created with UID: {event.uid} and calendar_id: {event.calendar_id}")
                return {"success": True, "uid": event.uid, "calendar_id": event.calendar_id}
            except Exception as e:
                print(f"Error parsing JSON response: {str(e)}")
                print(f"Raw Response Text: {response.text}")
                return {"success": False, "error": f"Error parsing JSON response: {str(e)}"}
        else:
            print(f"Event creation failed: {response.status_code} - {response.text}")
            return {"success": False, "error": f"Event creation failed: {response.status_code}"}

    except Exception as e:
        print(f"Error in creating calendar: {str(e)}")
        return {"success": False, "error": str(e)}

@login_required
@role_or_role_required(['admin', 'manager'])
def create_event(request):
    if request.method == "POST":
        form = EventForm(request.POST, user=request.user)
        if form.is_valid():
            shift_template = form.cleaned_data["shift_template"]
            users = form.cleaned_data["users"]
            date = form.cleaned_data["date"]
            time_zone = form.cleaned_data["time_zone"]

            warsaw_tz = pytz.timezone(settings.TIME_ZONE)
            shift_start = datetime.combine(date, shift_template.start)
            shift_end = datetime.combine(date, shift_template.end)

            if shift_end <= shift_start:
                shift_end += timedelta(days=1)

            shift_start = warsaw_tz.localize(shift_start)
            shift_end = warsaw_tz.localize(shift_end)
            shift_start_utc = shift_start.astimezone(pytz.UTC)

            duration_seconds = int((shift_end - shift_start).total_seconds())
            hours = duration_seconds // 3600
            minutes = (duration_seconds % 3600) // 60
            seconds = duration_seconds % 60
            duration_formatted = f"{hours:02d}:{minutes:02d}:{seconds:02d}"

            try:
                # 1. Tạo event trong database
                event = Event.objects.create(
                    title=shift_template.name,
                    start=shift_start_utc,
                    duration=duration_formatted,
                    time_zone=time_zone,
                    shift=shift_template
                )

                # 2. Tạo hoặc lấy CalendarParticipant từ User và gán vào event
                participants = []
                for user in users:
                    participant, _ = CalendarParticipant.objects.get_or_create(
                        email=user.email,
                        defaults={
                            "name": user.name or user.username,
                            "user": user,
                            "kind": "individual",
                            "participation_status": "accepted",
                        }
                    )
                    
                    pending_checkins = CheckTime.objects.filter(
                        user=user,
                        event=None,
                        is_check="checkin",
                        status__in=["no shift", "no shift - wrong location"],
                        active = True,
                        datetime__range=[shift_start - timedelta(minutes=300), shift_end + timedelta(minutes=300)]
                    )
                    
                    for checkin in pending_checkins:
                        checkin.event = event
                        checkin.status = "success"
                        checkin.save()
                        
                        log_event(request.user, f"Updated CheckTime {checkin.id} from 'no shift' to 'success' for user {user.email}", pending_checkins, request=request)
                        
                    pending_checkout = CheckTime.objects.filter(
                        user=user,
                        event=None,
                        is_check="checkout",
                        status__in=["no shift", "no shift - wrong location"],
                        active = True,
                        datetime__range=[shift_start - timedelta(minutes=300), shift_end + timedelta(minutes=300)]
                    )
                    for checkout in pending_checkout:
                        checkout.event = event
                        checkout.status = "success"
                        checkout.save()
                    
                        log_event(request.user, f"Updated CheckTime {checkout.id} to 'success' for user {user.email}", pending_checkout, request=request)
                        
                    participants.append(participant)
                        
                event.participants.set(participants)
                    
                # 3. Tạo event trên EGroupware
                response = create_calendar_on_egroupware(request, event, users)
                log_event(request.user, f"Created Event {event.id} on EGroupware", event, request=request)
                if response.get("success"):
                    # Đồng bộ participant_id từ API response nếu có
                    response_data = requests.get(
                        f"{settings.EGROUPWARE_API_URL}{request.user.username}/calendar/{response['calendar_id']}",
                        auth=(request.user.username, settings.EGROUPWARE_CREDENTIALS.get('password')),
                        headers={"Accept": "application/pretty+json"}
                    ).json()
                    api_participants = response_data.get("participants", {})
                    for participant_id, data in api_participants.items():
                        CalendarParticipant.objects.filter(email=data["email"]).update(participant_id=participant_id)

                    return JsonResponse({'success': True, 'message': 'Event created successfully!'})
                else:
                    event.delete()
                    return JsonResponse({'success': False, 'error': response.get("error")})

            except Exception as e:
                return JsonResponse({'success': False, 'error': str(e)})
        else:
            return JsonResponse({'success': False, 'error': form.errors})
    return JsonResponse({'success': False, 'error': 'Invalid request method.'})

def update_calendar_on_egroupware(request, event, users):
    username = request.user.username
    password = settings.EGROUPWARE_CREDENTIALS.get('password')
    url_egroupware = settings.EGROUPWARE_API_URL
    # Đảm bảo thời gian start là datetime aware với múi giờ Europe/Warsaw
    warsaw_tz = pytz.timezone(settings.TIME_ZONE)
    start = event.start

    # Nếu thời gian là naive, chuyển đổi về UTC trước, sau đó đổi sang Warsaw
    if is_naive(start):
        start = make_aware(start, timezone=pytz.UTC)

    # Chuyển đổi thời gian từ UTC sang múi giờ Europe/Warsaw
    start_timezone = start.astimezone(warsaw_tz)
    start_iso = start_timezone.isoformat()
    
    # Convert duration from HH:MM:SS to ISO format
    duration_parts = event.duration.split(':')
    hours = int(duration_parts[0])
    minutes = int(duration_parts[1]) if len(duration_parts) > 1 else 0
    duration_iso = f"PT{hours}H{minutes}M" if minutes else f"PT{hours}H"
    
    participants = []
    for user in users:
        participant = {
            "name": user.name,
            "email": user.email,
            "kind": "individual",
            "roles": {"optional": True},
            "participationStatus": "accepted",
        }
        participants.append(participant)
        
    payload = {
        "uid": event.uid,
        "title": event.title,
        "start": start_iso,  # Use ISO format without timezone offset
        "timeZone": event.time_zone,
        "duration": duration_iso,  # Use ISO format duration
        "participants": participants
    }
    print(f"Payload: {payload}")
    
    headers = {
        "Accept": "application/pretty+json",
        'Content-Type': 'application/json',
        "Prefer": "return=representation"
    }

    try:
        response = requests.put(
            f"{url_egroupware}{username}/calendar/{event.calendar_id}", 
            headers=headers, 
            json=payload, 
            auth=(username, password)
        )
        
        print(f"Response Status Code: {response.status_code}")
        print(f"Response Headers: {response.headers}")
        print(f"Response Content: {response.content}")

        if response.status_code in [200, 201, 204]:
            return {"success": True}
        else:
            print(f"Failed to update event {event.uid} on EGroupware: {response.status_code} - {response.text}")
            return {"success": False, "error": response.text}
    except Exception as e:
        print(f"Exception occurred while updating event {event.uid} on EGroupware: {str(e)}")
        return {"success": False, "error": str(e)}

@login_required
@role_or_role_required(['admin', 'manager'])
def edit_event(request, pk):
    event = get_object_or_404(Event, id=pk)
    if request.method == "POST":
        form = EventForm(request.POST, instance=event, user=request.user)
        if form.is_valid():
            shift_template = form.cleaned_data["shift_template"]
            users = form.cleaned_data["users"]
            date = form.cleaned_data["date"]
            time_zone = form.cleaned_data["time_zone"]

            warsaw_tz = pytz.timezone(settings.TIME_ZONE)
            shift_start = datetime.combine(date, shift_template.start)
            shift_end = datetime.combine(date, shift_template.end)

            if shift_end <= shift_start:
                shift_end += timedelta(days=1)

            shift_start = warsaw_tz.localize(shift_start)
            shift_end = warsaw_tz.localize(shift_end)
            shift_start_utc = shift_start.astimezone(pytz.UTC)

            duration_seconds = int((shift_end - shift_start).total_seconds())
            hours = duration_seconds // 3600
            minutes = (duration_seconds % 3600) // 60
            seconds = duration_seconds % 60
            duration_formatted = f"{hours:02d}:{minutes:02d}:{seconds:02d}"

            try:
                # 1. Cập nhật event trong database
                event.title = shift_template.name
                event.start = shift_start_utc
                event.duration = duration_formatted
                event.time_zone = time_zone
                event.shift = shift_template

                # 2. Cập nhật participants từ User
                participants = []
                for user in users:
                    participant, _ = CalendarParticipant.objects.get_or_create(
                        email=user.email,
                        defaults={
                            "name": user.name or user.username,
                            "user": user,
                            "kind": "individual",
                            "participation_status": "accepted",
                        }
                    )
                    
                    pending_checkins = CheckTime.objects.filter(
                        user=user,
                        event=None,
                        is_check="checkin",
                        status__in=["no shift", "no shift - wrong location"],
                        active = True,
                        datetime__range=[shift_start - timedelta(minutes=300), shift_end + timedelta(minutes=300)]
                    )
                    
                    for checkin in pending_checkins:
                        checkin.event = event
                        checkin.status = "success"
                        checkin.save()
                        
                        log_event(request.user, f"Updated CheckTime {checkin.id} from 'no shift' to 'success' for user {user.email}", pending_checkins, request=request)
                    
                    pending_checkout = CheckTime.objects.filter(
                        user=user,
                        event=None,
                        is_check="checkout",
                        status__in=["no shift", "no shift - wrong location"],
                        active = True,
                        datetime__range=[shift_start - timedelta(minutes=300), shift_end + timedelta(minutes=300)]
                    )
                    
                    for checkout in pending_checkout:
                        checkout.event = event
                        checkout.status = "success"
                        checkout.save()
                        
                        log_event(request.user, f"Updated CheckTime {checkout.id} to 'success' for user {user.email}", pending_checkout, request=request)
                        
                    participants.append(participant)
                event.participants.set(participants)
                event.save()
            
                # 3. Cập nhật trên EGroupware
                response = update_calendar_on_egroupware(request, event, users)
                log_event(request.user, f"Updated Event {event.id} on EGroupware", event, request=request)
                if response.get("success"):
                    return JsonResponse({'success': True, 'message': 'Event updated successfully!'})
                else:
                    event.refresh_from_db()
                    return JsonResponse({'success': False, 'error': response.get("error")})

            except Exception as e:
                return JsonResponse({'success': False, 'error': str(e)})
        return JsonResponse({'success': False, 'error': form.errors})
    else:
        duration_parts = event.duration.split(':') if event.duration else ['00', '00', '00']
        hours = int(duration_parts[0])
        minutes = int(duration_parts[1]) if len(duration_parts) > 1 else 0
        duration_iso = f"PT{hours}H{minutes}M" if minutes else f"PT{hours}H"
        start_date = event.start.strftime('%Y-%m-%d') if event.start else None

        # Lấy participant IDs từ CalendarParticipant (liên kết với User)
        participant_ids = list(event.participants.values_list('user__id', flat=True))
        print("Participant IDs:", participant_ids)
        
        event_data = {
            "id": event.id,
            "calendar_id": event.calendar_id,
            "title": event.title,
            "shift_template": str(event.shift.id) if event.shift else "",
            "duration": duration_iso,
            "time_zone": event.time_zone,
            "start": start_date,
            "participants": participant_ids  # Dùng User IDs
        }
        return JsonResponse(event_data)

def delete_calendar_event_from_egroupware(request, calendar_id):
    username = request.user.username
    password = settings.EGROUPWARE_CREDENTIALS.get('password')
    url_egroupware = settings.EGROUPWARE_API_URL
    url = f'{url_egroupware}{username}/calendar/{calendar_id}'
    headers = {
        'Accept': 'application/json'
    }

    try:
        response = requests.delete(url, headers=headers, auth=(username, password))
        log_event(request.user, f"Deleted Event {calendar_id} from EGroupware", calendar_id, request=request)
        if response.status_code == 204:  # 204 No Content
            return {"success": True}
        else:
            return {"success": False, "error": f"API Error: {response.status_code} - {response.text}"}
    except requests.RequestException as e:
        return {"success": False, "error": f"Error connecting to EGroupware: {str(e)}"}

@csrf_exempt
@login_required
@role_or_role_required(['admin', 'manager'])
def delete_event(request, event_id):
    if request.method != 'DELETE':
        return JsonResponse({'success': False, 'error': 'Method not allowed'}, status=405)
        
    try:
        # Lấy sự kiện từ database
        event = Event.objects.get(id=event_id)
        calendar_id = event.calendar_id

        # Xóa sự kiện trên EGroupware
        if calendar_id:
            egroupware_response = delete_calendar_event_from_egroupware(request, calendar_id)
            if not egroupware_response.get('success'):
                return JsonResponse({'success': False, 'error': egroupware_response.get('error')})

        # Cập nhật trạng thái sự kiện trong database
        event.is_active = 0
        event.is_deleted = 1
        event.save()

        return JsonResponse({'success': True, 'message': 'Event deleted successfully!'})
    except Event.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Event not found.'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

def next_week(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if request.method == 'POST':
        next = event
        next.id = None
        next.start += timedelta(days=7)
        # next.duration += timedelta(days=7)
        next.save()
        return JsonResponse({'message': 'Sucess!'})
    else:
        return JsonResponse({'message': 'Error!'}, status=400)

def next_day(request, event_id):

    event = get_object_or_404(Event, id=event_id)
    if request.method == 'POST':
        next = event
        next.id = None
        next.start += timedelta(days=1)
        # next.end += timedelta(days=1)
        next.save()
        return JsonResponse({'message': 'Sucess!'})
    else:
        return JsonResponse({'message': 'Error!'}, status=400)