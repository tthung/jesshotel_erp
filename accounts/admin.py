from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from accounts import models
from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm, AdminPasswordChangeForm
from django.urls import path
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.shortcuts import render
from accounts.forms import CustomAdminPasswordChangeForm
from api.models.dotykacka_employee import DotykackaEmployee

class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = models.User
        fields = ('username', 'email', 'name', 'password1', 'password2')

class CustomUserChangeForm(UserChangeForm):
    class Meta:
        model = models.User
        fields = ('username', 'email', 'name', 'password', 'is_superuser', 'is_manager', 'is_staff', 'is_active', 'location', 'dotykacka_employee')

    def clean_password(self):
        # Nếu password được thay đổi và không phải là hashed, mã hóa nó
        password = self.cleaned_data.get('password')
        if password and not password.startswith('pbkdf2_sha256$'):  # Kiểm tra xem đã hashed chưa
            self.instance.set_password(password)
        return password  # Trả về giá trị gốc (hashed) để hiển thị trong admin
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["dotykacka_employee"].queryset = DotykackaEmployee.objects.filter(
            deleted=False, enabled=True
        )
    
# Register your models here.
@admin.register(models.User)
class UserAdmin(BaseUserAdmin):
    form = CustomUserChangeForm
    add_form = CustomUserCreationForm

    list_display = [
        "id",
        "username",
        "password",
        "email",
        "name",
        "is_superuser",
        "is_manager",
        "is_staff",
        "is_active",
        "group_list",
        "date_joined",
        "last_updated",
        "location",
        "dotykacka_employee",
    ]
    list_filter = ["username", "email"]
    search_fields = ["name"]

    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('name', 'email')}),
        ('Permissions', {'fields': ('is_superuser', 'is_manager', 'is_staff',  'is_active', 'groups', 'user_permissions')}),
        ('Location', {'fields': ('location',)}),
        ('Dotykacka Employee', {'fields': ('dotykacka_employee',)}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'name', 'password1', 'password2', 'is_superuser', 'is_manager', 'is_staff', 'is_active', 'location', 'dotykacka_employee'),
        }),
    )
    readonly_fields = ('date_joined', 'last_updated', 'last_login')
    
    def group_list(self, obj):
        return ", ".join([g.name for g in obj.groups.all()])
    group_list.short_description = 'Groups'
    
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('<id>/password/', self.admin_site.admin_view(self.custom_change_password), name='auth_user_password_change'),
        ]
        return custom_urls + urls  # Thêm URL tùy chỉnh trước URL mặc định

    def custom_change_password(self, request, id, form_url=''):
        user = self.get_object(request, id)
        if not user:
            return HttpResponseRedirect(reverse('admin:index'))

        if request.method == 'POST':
            form = CustomAdminPasswordChangeForm(user, request.POST)
            if form.is_valid():
                form.save()
                self.message_user(request, f"Password for {user.username} changed successfully.")
                return HttpResponseRedirect(reverse('admin:accounts_user_change', args=(user.id,)))
        else:
            form = CustomAdminPasswordChangeForm(user)

        context = {
            'title': f'Change password: {user.username}',
            'form': form,
            'user': user,
            'opts': self.model._meta,
            'app_label': self.model._meta.app_label,
        }
        return render(request, 'accounts/request_password.html', context)

@admin.register(models.ExtendedGroup)
class GroupAdmin(admin.ModelAdmin):
    model = models.ExtendedGroup
    list_display = [
        "id",
        "egroupware_group_id",
        "email_manager",
        "group",
    ]
    list_filter = ["egroupware_group_id"]
    search_fields = ["egroupware_group_id"]

@admin.register(models.EventLog)
class EventLogAdmin(admin.ModelAdmin):
    model = models.EventLog
    list_display = [
        "id",
        "user",
        "full_name",
        "action_data",
        "action",
        "location",
        "ssid",
        "bssid",
        "ip_address",
        "client_ip",
        "default_gateway",
        "datetime",
        "funtion_version",
    ]
    list_filter = ["user"]
    search_fields = ["name"]