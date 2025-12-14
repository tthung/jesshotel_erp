import django_tables2 as tables
from django.utils.html import format_html
from django.urls import reverse
from .models import TaskTemplate, LocationIdentify
        
class LocationIdentifyTable(tables.Table):
    edit = tables.Column(empty_values=(), orderable=False, verbose_name='Edit')

    class Meta:
        model = LocationIdentify
        template_name = "django_tables2/bootstrap.html"
        fields = ('id', 'name', 'ssid', 'bssid', 'client_ip', 'default_gateway', 'update_by', 'updated_at')  # Include the fields you want to show in the table
    
    def render_edit(self, record):
        # Return a button with data-url attribute
        return format_html(
            '<button class="btn btn-secondary edit-button" data-url="{}">Edit</button>',
            reverse('calendarapp:edit_location', kwargs={'pk': record.pk})
        )
