import django_tables2 as tables
from django.utils.html import format_html
from django.urls import reverse
from .models import CheckTime

class CheckTimeTable(tables.Table):
    class Meta:
        model = CheckTime
        template_name = "django_tables2/bootstrap.html"
        fields = ('id', 'user', 'status', 'is_check', 'datetime', 'active', 'log')
