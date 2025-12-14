from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django_tables2 import RequestConfig
from calendarapp.models import LocationIdentify
from ssoegw.models import EmailAlias
from ssoegw.tables import EmailAliasTable
from ssoegw.forms import EmailAliasForm
from accounts.logging_utils import log_event
    
@login_required 
def email_alias_view(request): 
    table = EmailAliasTable(EmailAlias.objects.all()) 
    RequestConfig(request).configure(table) 
    form = EmailAliasForm()
    return render(request, 'ssoegw/email_alias.html', {'table': table, 'form': form})

@login_required
def add_email_alias(request):
    if request.method == 'POST':
        form = EmailAliasForm(request.POST)
        if form.is_valid():
            task_template = form.save(commit=False)
            task_template.update_by = request.user  # Gán người chỉnh sửa ban đầu
            task_template.save()
            messages.success(request, 'Role added successfully!')
            log_event(request.user, 'Add Role', form.instance, request=request)
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    else:
        form = EmailAliasForm()
        return JsonResponse({'form': form.as_p()})

@login_required
def edit_email_alias(request, pk):
    address = get_object_or_404(EmailAlias, pk=pk)
    if request.method == 'POST':
        form = EmailAliasForm(request.POST, instance=address)
        if form.is_valid():
            task_template = form.save(commit=False)
            task_template.update_by = request.user
            task_template.save()
            messages.success(request, 'Role updated successfully!')
            log_event(request.user, 'Add Role', form.instance, request=request)
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    else:
        form = EmailAliasForm(instance=address)
        return JsonResponse({'form': form.as_p()})
