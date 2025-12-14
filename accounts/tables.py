import django_tables2 as tables
from django.utils.html import format_html
from django.urls import reverse
from .models import User, EventLog
 
class UserTable(tables.Table):
    edit = tables.Column(empty_values=(), orderable=False, verbose_name='Edit')

    class Meta:
        model = User
        template_name = "django_tables2/bootstrap.html"
        fields = ('id', 'username', 'name', 'email', 'is_superuser', 'is_manager', 'is_staff', 'is_active', 'date_joined', 'last_updated', 'last_login')  # Include the fields you want to show in the table
    
    def render_edit(self, record):
        # Return a button with data-url attribute
        return format_html(
            '<button class="btn btn-secondary edit-button" data-url="{}">Edit</button>',
            reverse('accounts:edit_user_register', kwargs={'pk': record.pk})
        )
        
class EventLogTable(tables.Table):
    class Meta:
        model = EventLog
        template_name = "django_tables2/bootstrap.html"
        fields = ('id', 'user', 'full_name', 'action_data', 'action','location', 'ssid', 'bssid', 'ip_address', 'client_ip', 'default_gateway', 'datetime')