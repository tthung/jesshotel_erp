from django.conf import settings
from calendarapp.models import Event, CalendarParticipant, CalendarParticipantRoles, ByDay, ByMonthDay, RecurrenceRule
from accounts.models import User
import requests
import pytz
from datetime import datetime, timedelta
import re
import isodate
from isodate import parse_datetime
from django.core.cache import cache

def get_calendar_entries_with_sync_token(username, password):
    url_egroupware = settings.EGROUPWARE_API_URL
    url = f"{url_egroupware}{username}/calendar/"
    headers = {
        "Accept": "application/pretty+json",
    }

    params = {}
    
    # Lấy token từ cache
    sync_token_key = f"sync_token_{username}"
    token = cache.get(sync_token_key)
    if token:
        params["sync-token"] = token

    try:
        response = requests.get(url, headers=headers, params=params, auth=(username, password), timeout=30)
        print(f"Request URL: {response.url}")
        print(f"Response Status Code: {response.status_code}")
        print(f"Response Text: {response.text}")

        if response.status_code == 200:
            json_data = response.json()

            # Cập nhật token nếu có token mới
            new_token = json_data.get("sync-token")
            if new_token:
                print(f"[SYNC] New sync token: {new_token}")
                cache.set(sync_token_key, new_token, timeout=None)

            # Trả về dữ liệu đã được lọc theo token
            return json_data

        return {"error": f"Status {response.status_code}: {response.text}"}
    except requests.exceptions.Timeout:
        return {'error': 'Request timed out'}
    except requests.exceptions.RequestException as e:
        return {'error': str(e)}
    
def save_participants(participants_data):
    participants = []
    for participant_id, data in participants_data.items():
        email = data.get("email")
        user = User.objects.filter(email=email).first()
        participant, _ = CalendarParticipant.objects.update_or_create(
            email=email,
            defaults={
                "name": data.get("name"),
                "participant_id": participant_id,
                "kind": data.get("kind"),
                "participation_status": data.get("participationStatus"),
                "user": user,
            },
        )
        
        # Lưu các roles cho participant
        roles_data = data.get("roles", {})
        participant_roles = []

        # Kiểm tra và tạo các vai trò dựa trên các thuộc tính boolean
        if roles_data.get("owner", False):
            role, _ = CalendarParticipantRoles.objects.get_or_create(
                name="owner", defaults={"is_owner": True, "is_chair": True}
            )
            participant_roles.append(role)

        if roles_data.get("chair", False):
            role, _ = CalendarParticipantRoles.objects.get_or_create(
                name="chair", defaults={"is_chair": True, "is_owner": True}
            )
            participant_roles.append(role)

        if roles_data.get("attendee", False):
            role, _ = CalendarParticipantRoles.objects.get_or_create(
                name="attendee", defaults={"is_attendee": True}
            )
            participant_roles.append(role)

        if roles_data.get("informational", False):
            role, _ = CalendarParticipantRoles.objects.get_or_create(
                name="informational", defaults={"is_informational": True}
            )
            participant_roles.append(role)

        if roles_data.get("optional", False):
            role, _ = CalendarParticipantRoles.objects.get_or_create(
                name="optional", defaults={"is_optional": True}
            )
            participant_roles.append(role)

        # Gán các roles cho participant
        participant.roles.set(participant_roles)
        participant.save()

        participants.append(participant)
    
    return participants

def save_recurrence_rules(event, recurrence_rules_data):
    recurrence_rule_instances = []  # Danh sách các RecurrenceRule để liên kết với Event
    for rule_data in recurrence_rules_data:
        # Xử lý by_day
        by_day = None
        if "byDay" in rule_data:
            by_day_data = rule_data["byDay"]
            by_day, _ = ByDay.objects.get_or_create(
                days=by_day_data.get("day"),
                defaults={"nth_of_period": by_day_data.get("nthOfPeriod")},
            )

        # Xử lý by_month_day
        by_month_day = None
        if "byMonthDay" in rule_data:
            by_month_day_data = rule_data["byMonthDay"]
            if isinstance(by_month_day_data, list):
                by_month_day, _ = ByMonthDay.objects.get_or_create(days=by_month_day_data[0])

        # Tìm hoặc tạo RecurrenceRule
        recurrence_rule, created = RecurrenceRule.objects.update_or_create(
            frequency=rule_data.get("frequency"),
            interval=rule_data.get("interval"),
            until=rule_data.get("until"),
            by_day=by_day,
            by_month_day=by_month_day,
        )

        # Thêm RecurrenceRule vào danh sách
        recurrence_rule_instances.append(recurrence_rule)

    # Gắn tất cả RecurrenceRule vào Event
    event.recurrence_rules.set(recurrence_rule_instances)
    event.save()

def save_events(json_data):
    responses = json_data.get("responses", {})
    setting_time_zone = pytz.timezone(settings.TIME_ZONE)  # Đảm bảo múi giờ từ settings

    for path, data in responses.items():
        calendar_id_match = re.search(r'/calendar/(\d+)', path)
        if not calendar_id_match:
            continue
        calendar_id = int(calendar_id_match.group(1))

        # Lấy thời gian bắt đầu từ API
        start_datetime = data.get("start")
        duration_iso = data.get("duration")
        end_datetime = None
        duration_formatted = "00:00:00"

        if start_datetime:
            try:
                # Chuyển đổi từ chuỗi ISO 8601 thành đối tượng datetime
                start_datetime = isodate.parse_datetime(start_datetime)

                # Kiểm tra và thêm múi giờ nếu là naive datetime
                if start_datetime.tzinfo is None:
                    start_datetime = setting_time_zone.localize(start_datetime)

                # Chuyển đổi sang UTC trước khi lưu
                start_datetime = start_datetime.astimezone(pytz.UTC)

                # Xử lý thời lượng từ ISO 8601
                if duration_iso:
                    duration = isodate.parse_duration(duration_iso)
                    if isinstance(duration, timedelta):
                        duration_seconds = int(duration.total_seconds())
                        end_datetime = start_datetime + timedelta(seconds=duration_seconds)
                        hours, remainder = divmod(duration_seconds, 3600)
                        minutes, seconds = divmod(remainder, 60)
                        duration_formatted = f"{int(hours):02}:{int(minutes):02}:{int(seconds):02}"
                    else:
                        print(f"Warning: Duration format is not timedelta for event ID {calendar_id}")
                else:
                    print(f"Warning: No duration for event ID {calendar_id}")
            except Exception as e:
                print(f"Error processing datetime for event ID {calendar_id}: {e}")

        # Xử lý trường hợp thiếu end_datetime
        if not end_datetime and duration_iso:
            try:
                duration = isodate.parse_duration(duration_iso)
                if isinstance(duration, timedelta):
                    duration_seconds = int(duration.total_seconds())
                    end_datetime = start_datetime + timedelta(seconds=duration_seconds)
                    hours, remainder = divmod(duration_seconds, 3600)
                    minutes, seconds = divmod(remainder, 60)
                    duration_formatted = f"{int(hours):02}:{int(minutes):02}:{int(seconds):02}"
            except Exception as e:
                print(f"Error processing duration for event ID {calendar_id}: {e}")

        # Lưu hoặc cập nhật Event
        event, created = Event.objects.update_or_create(
            calendar_id=calendar_id,
            defaults={
                "uid": data.get("uid"),
                "prod_id": data.get("prodId"),
                "title": data.get("title"),
                "created": data.get("created"),
                "updated": data.get("updated"),
                "start": start_datetime,
                "end": end_datetime,
                "duration": duration_formatted,
                "time_zone": data.get("timeZone"),
                "status": data.get("status"),
                "priority": data.get("priority"),
                "privacy": data.get("privacy"),
                "sequence": data.get("sequence"),
                "description": data.get("description"),
            },
        )
        if created:
            print(f"Created event {calendar_id}: {event.title}")
        else:
            print(f"Updated event {calendar_id}: {event.title}")

        # Lưu participants cho sự kiện này
        participants_data = data.get("participants", {})
        participants = save_participants(participants_data)
        event.participants.set(participants)  # Gán participants vào event

    print("Event cleanup complete.")