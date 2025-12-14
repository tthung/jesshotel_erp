from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views import View
from django.http import JsonResponse
from django.shortcuts import render
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import Group
from datetime import datetime, timedelta
from webpush.models import PushInformation, SubscriptionInfo
from calendarapp.models import Event
from ssoegw.models import Employee
from checktime.models import CheckTime
import json

class DashboardView(LoginRequiredMixin, View):
    login_url = "ssoegw:login"
    template_name = "calendarapp/dashboard.html"

    def get(self, request, *args, **kwargs):
        user_email = request.user.email

        events = Event.objects.get_user_all_events(user_email)
        running_events = Event.objects.get_user_running_events(user_email)
        completed_events = Event.objects.get_user_completed_events(user_email)
        upcoming_events = Event.objects.get_user_upcoming_events(user_email)

        latest_events = events.order_by("-start")[:10]

        context = {
            "total_event": events.count(),
            "running_events": running_events,
            "latest_events": latest_events,
            "completed_events": completed_events.count(),
            "upcoming_events": upcoming_events,
            'parent': 'pages',
            'segment': 'home'
        }
        return render(request, self.template_name, context)
    
class MembersInGroupView(LoginRequiredMixin, View):
    login_url = "ssoegw:login"
    template_name = "calendarapp/members_in_group.html"

    def get(self, request, *args, **kwargs):
        today = timezone.localdate()
        start_of_day = timezone.make_aware(datetime.combine(today, datetime.min.time()))
        end_of_day = start_of_day + timedelta(days=1)

        checkins = CheckTime.objects.filter(
            is_check="checkin",
            status="success",
            active=True,
            datetime__gte=start_of_day,
            datetime__lt=end_of_day
        ).values_list("user_id", flat=True)

        checkouts = CheckTime.objects.filter(
            is_check="checkout",
            status="success",
            active=True,
            datetime__gte=start_of_day,
            datetime__lt=end_of_day
        ).values_list("user_id", flat=True)

        active_user_ids = set(checkins) - set(checkouts)

        group_data = []
        groups = Group.objects.all()

        for group in groups:
            employees = Employee.objects.filter(groups=group)

            active_members = []
            deactive_members = []

            for employee in employees:
                member_data = {
                    "name": employee.user.name or employee.user.username,
                    "avatar": employee.picture if employee.picture else "/static/assets/img/default-avatar.jpg"
                }

                if employee.user.id in active_user_ids:
                    active_members.append(member_data)
                else:
                    deactive_members.append(member_data)

            group_data.append({
                "group_name": group.name,
                "active_members": active_members,
                "deactive_members": deactive_members,
            })

        context = {
            "groups": group_data,
            'parent': 'pages',
            'segment': 'members_in_group'
        }
        return render(request, self.template_name, context)

@csrf_exempt
def save_push_subscription(request):
    if request.method == "POST":
        try:
            subscription_data = json.loads(request.body.decode('utf-8'))
            subscription, created = SubscriptionInfo.objects.get_or_create(
                endpoint=subscription_data['endpoint'],
                defaults={
                    'p256dh': subscription_data['keys']['p256dh'],
                    'auth': subscription_data['keys']['auth'],
                    'user_agent': request.META.get('HTTP_USER_AGENT', '')
                }
            )
            PushInformation.objects.update_or_create(
                user=request.user,
                subscription=subscription,
                defaults={'subscription': subscription}
            )
            return JsonResponse({"success": True})
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)}, status=400)
    return JsonResponse({"success": False}, status=400)