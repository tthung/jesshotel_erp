# calendarapp/utils.py
from calendar import HTMLCalendar
from django.conf import settings
from django.utils import timezone
from calendarapp.models import Event, LocationPoint
from calendarapp.api import get_calendar_entries_with_sync_token, save_events
import logging

logger = logging.getLogger(__name__)

def resolve_location_point(slug_or_none: str):
    if not slug_or_none:
        return None
    return LocationPoint.objects.filter(slug=slug_or_none, active=True).first()


def sync_calendar_events(username, password):
    """
    Đồng bộ calendar sử dụng sync-token (nếu có) để tối ưu hóa.
    """
    calendar_entries = get_calendar_entries_with_sync_token(username, password)

    if 'error' in calendar_entries:
        logger.error(f"[SYNC] Lỗi khi đồng bộ calendar: {calendar_entries['error']}")
        return False

    try:
        save_events(calendar_entries)  # Hàm hiện tại bạn đang dùng để lưu event
        logger.info(f"[SYNC] Đồng bộ calendar thành công cho user {username}")
        return True
    except Exception as e:
        logger.error(f"[SYNC] Lỗi khi lưu event: {e}")
        return False

class Calendar(HTMLCalendar):
    def __init__(self, year=None, month=None):
        self.year = year
        self.month = month
        super(Calendar, self).__init__()

    # formats a day as a td
    # filter events by day
    def formatday(self, day, events):
        events_per_day = events.filter(start__day=day)
        d = ""
        for event in events_per_day:
            d += f"<li> {event.get_html_url} </li>"
        if day != 0:
            return f"<td><span class='date'>{day}</span><ul> {d} </ul></td>"
        return "<td></td>"

    # formats a week as a tr
    def formatweek(self, theweek, events):
        week = ""
        for d, weekday in theweek:
            week += self.formatday(d, events)
        return f"<tr> {week} </tr>"

    # formats a month as a table
    # filter events by year and month
    def formatmonth(self, withyear=True):
        events = Event.objects.filter(
            start__year=self.year, start__month=self.month
        )
        cal = (
            '<table border="0" cellpadding="0" cellspacing="0" class="calendar">\n'
        )  # noqa
        cal += (
            f"{self.formatmonthname(self.year, self.month, withyear=withyear)}\n"
        )  # noqa
        cal += f"{self.formatweekheader()}\n"
        for week in self.monthdays2calendar(self.year, self.month):
            cal += f"{self.formatweek(week, events)}\n"
        return cal

