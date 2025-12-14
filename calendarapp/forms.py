from django.forms import Form,ModelForm, DateInput, TimeInput, TextInput, Textarea, Select, CheckboxInput, DateTimeInput, DateTimeField, DurationField, SelectMultiple, ModelChoiceField, ModelMultipleChoiceField, DateField, ChoiceField
from calendarapp.models import Event, EventMember, TaskTemplate, LocationIdentify, ShiftTemplate, RecurrenceRule, CalendarParticipant
from accounts.models import User
from datetime import timedelta
from django.utils import timezone
from django.db.models import Q
from django.contrib.auth.models import Group

class EventForm(ModelForm):
    shift_template = ModelChoiceField(
        queryset=ShiftTemplate.objects.none(),
        required=True,
        widget=Select(attrs={"class": "w-full px-3 py-2 border rounded-lg mb-4"}),
        label="Shift Template",
    )
    users = ModelMultipleChoiceField(
        queryset=User.objects.none(),
        required=True,
        widget=SelectMultiple(attrs={
            "class": "choices-multi w-full px-3 py-2 border rounded-lg mb-4",
            "multiple": True,
        }),
        label="Participants",
    )
    date = DateField(
        widget=DateInput(attrs={"type": "date", "class": "w-full px-3 py-2 border rounded-lg mb-4"}),
        label="Date",
        required=True,
    )

    class Meta:
        model = Event
        fields = ["shift_template", "users", "duration", "time_zone"]
        widgets = {
            "duration": Select(attrs={"class": "w-full px-3 py-2 border rounded-lg mb-4"}),
            "time_zone": Select(attrs={"class": "w-full px-3 py-2 border rounded-lg mb-4"}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

        # Lấy roles và groups từ Employee
        roles = []
        groups = Group.objects.none()
        if hasattr(user, 'employee'):
            roles = list(user.employee.roles.values_list('name', flat=True))
            groups = user.employee.groups.all()

        # Superuser hoặc Admin
        if user.is_superuser or "admin" in roles:
            self.fields["users"].queryset = User.objects.filter(is_active=True).order_by('name')
            self.fields["shift_template"].queryset = ShiftTemplate.objects.filter(active=True).order_by('name')

        # Manager hoặc có role "manager"
        elif user.is_manager or "manager" in roles:
            self.fields["users"].queryset = User.objects.filter(employee__groups__in=groups, is_active=True).distinct().order_by('name')
            self.fields["shift_template"].queryset = ShiftTemplate.objects.filter(group__in=groups, active=True).distinct().order_by('name')

        # Nhân viên thường
        else:
            self.fields["users"].queryset = User.objects.filter(id=user.id).order_by('name')
            self.fields["shift_template"].queryset = ShiftTemplate.objects.none()

        # Hiển thị tên
        self.fields["users"].label_from_instance = lambda obj: obj.name or obj.username

class FilterUserGroupForm(Form):
    MODE_CHOICES = (
        ('', '--Select--'),
        ('user', 'User'),
        ('group', 'Group'),
    )
    mode = ChoiceField(
        choices=MODE_CHOICES, 
        required=False, 
        widget=Select(attrs={"class": "border-2 border-gray-300 rounded px-2 py-2"}),
        label="Filter By")
    group = ModelChoiceField(
        queryset=Group.objects.none(), 
        required=False,
        widget=Select(attrs={"class": "border-2 border-gray-300 rounded px-2 py-2"}),
        label="Group")
    user = ModelChoiceField(
        queryset=User.objects.none(), 
        required=False,
        widget=Select(attrs={"class": "choices-multi w-50 border-2 border-gray-300 rounded px-2 py-2"}),
        label="User")

    def __init__(self, *args, **kwargs):
        current_user = kwargs.pop("user")
        super().__init__(*args, **kwargs)

        # Lọc theo quyền
        if current_user.is_superuser:
            self.fields['user'].queryset = User.objects.filter(is_active=True).order_by('name')
            self.fields['group'].queryset = Group.objects.all()
        elif current_user.is_manager:
            groups = current_user.employee.groups.all()
            self.fields['user'].queryset = User.objects.filter(employee__groups__in=groups, is_active=True).order_by('name')
            self.fields['group'].queryset = groups
        
class LocationIdentifyForm(ModelForm):
    class Meta:
        model = LocationIdentify
        fields = ['name', 'ssid', 'bssid', 'client_ip', 'default_gateway']
        widgets = {
            "name": TextInput(
                attrs={
                    "class": "form-control", 
                    "placeholder": "Enter name"
                }
            ),
            "ssid": TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "location"
                },
            ),
            "bssid": TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "address"
                },
            ),
            "client_ip": TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "default gateway"
                },
            ),
            "default_gateway": TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "default gateway"
                },
            ),
        }