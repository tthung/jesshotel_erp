from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django_tables2 import RequestConfig
from accounts.models import EventLog
from accounts.tables import EventLogTable

@login_required
def event_log_list(request):
    table = EventLogTable(EventLog.objects.all().order_by('-id', '-datetime'))
    RequestConfig(request).configure(table)
    return render(request, 'accounts/event_log.html', {'table': table})