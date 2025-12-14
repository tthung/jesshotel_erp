from django.forms import FileField, ClearableFileInput, ModelForm, DateInput, TimeInput, TextInput, Textarea, Select, CharField, PasswordInput, EmailInput, CheckboxInput, DateTimeInput, BooleanField, CheckboxSelectMultiple, ModelMultipleChoiceField, URLInput 
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password

from ssoegw.models.infolog_link import InfologLink
from .models import Employee, Infolog, InfologParticipant, Address, EmailAlias, UserRole
from django.contrib.auth.models import Group

class GroupForm(ModelForm):
    class Meta:
        model = Group
        fields = ['name', 'permissions']
        widgets = {
            "name": TextInput(attrs={"class": "form-control", "placeholder": "Enter group name"}),
        }

class UserRoleForm(ModelForm):
    class Meta:
        model = UserRole
        fields = ['name']
        widgets = {
            "name": TextInput(attrs={"class": "form-control", "placeholder": "Enter role name"}),
        }

class EmailAliasForm(ModelForm):
    class Meta:
        model = EmailAlias
        fields = ['alias']
        widgets = {
            "email": TextInput(attrs={"class": "form-control", "placeholder": "Enter email alias"}),
        }

class AddressForm(ModelForm):
    class Meta:
        model = Address
        fields = ['street_address', 'locality',
                  'region', 'postal_code', 'country']
        widgets = {
            "street_address": TextInput(attrs={"class": "form-control", "placeholder": "Enter street address"}),
            "locality": TextInput(attrs={"class": "form-control", "placeholder": "Enter locality"}),
            "region": TextInput(attrs={"class": "form-control", "placeholder": "Enter region"}),
            "postal_code": TextInput(attrs={"class": "form-control", "placeholder": "Enter postal code"}),
            "country": TextInput(attrs={"class": "form-control", "placeholder": "Enter country"}),
        }
class EmployeeForm(ModelForm):
    roles = ModelMultipleChoiceField(
        queryset=UserRole.objects.all(),
        widget=CheckboxSelectMultiple(attrs={'class': 'form-check-label'}),
        required=False  # Thêm required=False nếu không bắt buộc phải chọn
    )
    
    # Sử dụng ModelMultipleChoiceField để chọn nhiều nhóm (groups)
    groups = ModelMultipleChoiceField(
        queryset=Group.objects.all(),
        widget=CheckboxSelectMultiple(attrs={'class': 'form-check-label'}),
        required=False
    )

    # Sử dụng ModelMultipleChoiceField để chọn nhiều email alias
    email_aliases = ModelMultipleChoiceField(
        queryset=EmailAlias.objects.all(),
        widget=CheckboxSelectMultiple(attrs={'class': 'form-check-label'}),
        required=False
    )
    class Meta:
        model = Employee
        fields = ['user', 'email_verified', 'phone_number', 'addresses', 'family_name', 'given_name', 'middle_name', 'nickname', 'profile',
                  'picture', 'website', 'gender', 'birthdate', 'zoneinfo', 'locale', 'updated_at', 'roles', 'groups', 'email_aliases']
        widgets = {
            "user": Select(
                attrs={
                    "class": "form-control"
                }
            ),
            "email_verified": CheckboxInput(
                attrs={
                    "class": "form-check-label"
                }
            ),
            "phone_number": TextInput(
                attrs={
                    "class": "form-control"
                }
            ),
            "addresses": TextInput(
                attrs={
                    "class": "form-control"
                }
            ),
            "family_name": TextInput(
                attrs={
                    "class": "form-control"
                }
            ),
            "given_name": TextInput(
                attrs={
                    "class": "form-control"
                }
            ),
            "middle_name": TextInput(
                attrs={
                    "class": "form-control"
                }
            ),
            "nickname": TextInput(
                attrs={
                    "class": "form-control"
                }
            ),
            "profile": TextInput(
                attrs={
                    "class": "form-control"
                }
            ),
            "picture": TextInput(
                attrs={
                    "class": "form-control"
                }
            ),
            "website": TextInput(
                attrs={
                    "class": "form-control"
                }
            ),
            "gender": Select(
                attrs={
                    "class": "form-control"
                }
            ),
            "birthdate": DateInput(
                attrs={
                    "class": "form-control",
                    "type": "date",
                    "placeholder": "YYYY-MM-DD"
                }
            ),
            "zoneinfo": TextInput(
                attrs={
                    "class": "form-control"
                }
            ),
            "locale": TextInput(
                attrs={
                    "class": "form-control"
                }
            ),
            "updated_at": TextInput(
                attrs={
                    "class": "form-control"
                }
            ),
        }

class EmployeeProfileForm(ModelForm):
    """ Form để sửa thông tin profile nhân viên """
    class Meta:
        model = Employee
        fields = [
            'family_name', 'given_name', 'middle_name', 'nickname', 
            'profile', 'picture', 'website', 'gender', 'birthdate', 'phone_number'
        ]
        widgets = {
            'family_name': TextInput(attrs={'class': 'form-control'}),
            'given_name': TextInput(attrs={'class': 'form-control'}),
            'middle_name': TextInput(attrs={'class': 'form-control'}),
            'nickname': TextInput(attrs={'class': 'form-control'}),
            'profile': URLInput(attrs={'class': 'form-control'}),
            'picture': URLInput(attrs={'class': 'form-control'}),
            'website': URLInput(attrs={'class': 'form-control'}),
            'gender': Select(attrs={'class': 'form-control'}),
            'birthdate': DateInput(attrs={'class': 'form-control', 'type': 'date', 'placeholder': 'YYYY-MM-DD'}),
            'phone_number': TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Cải thiện giao diện form, ví dụ cho các trường kiểu CharField
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})
            
class InfologForm(ModelForm):
    class Meta:
        model = Infolog
        fields = ['title', 'start', 'time_zone', 'due', 'description', 'priority', 'privacy', 'infolog_type', 'infolog_participants']
        widgets = {
            "title": TextInput(attrs={"class": "form-control", "placeholder": "Enter infolog title"}),
            "start": DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"}, format="%Y-%m-%dT%H:%M:%S"),
            "due": DateTimeInput(attrs={"type": "datetime-local", "class": "form-control"}, format="%Y-%m-%dT%H:%M:%S"),
            "description": Textarea(attrs={"class": "form-control", "placeholder": "Enter infolog description"}),
            "priority": Select(attrs={"class": "form-control"}),
            "privacy": Select(attrs={"class": "form-control"}),
            "infolog_type": Select(attrs={"class": "form-control"}),
            "time_zone": Select(attrs={"class": "form-control"}),
            "infolog_participants": CheckboxSelectMultiple(attrs={"class": "form-check-label"}),
        }

class InfologParticipantForm(ModelForm):
    class Meta:
        model = InfologParticipant
        fields = ['name', 'email', 'roles']
        widgets = {
            "name": TextInput(attrs={"class": "form-control", "placeholder": "Participant Name"}),
            "email": EmailInput(attrs={"class": "form-control", "placeholder": "Participant Email"}),
            "roles": CheckboxSelectMultiple(attrs={"class": "form-check-label"}),  # Sử dụng CheckboxSelectMultiple nếu roles có thể chọn nhiều
        }

class InfologLinkFileUploadForm(ModelForm):
    file = FileField(
        label="Choose a file",
        widget=ClearableFileInput(attrs={"class": "form-control"}),
    )
    class Meta:
        model = InfologLink
        fields = ['infolog', 'file']  # Thêm trường file vào form
        widgets = {
            "infolog": Select(attrs={"class": "form-control"}),  # Dropdown chọn Infolog
        }