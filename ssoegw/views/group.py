from django.contrib.auth.models import Group
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib import messages
from django.http import JsonResponse
from django_tables2 import RequestConfig
from ssoegw.tables import GroupTable
from ssoegw.forms import GroupForm
from accounts.logging_utils import log_event
    
@login_required 
def group_view(request): 
    table = GroupTable(Group.objects.all()) 
    RequestConfig(request).configure(table) 
    form = GroupForm()
    return render(request, 'ssoegw/group.html', {'table': table, 'form': form})

@login_required
def add_group(request):
    if request.method == 'POST':
        form = GroupForm(request.POST)
        if form.is_valid():
            task_template = form.save(commit=False)
            task_template.update_by = request.user  # Gán người chỉnh sửa ban đầu
            task_template.save()
            messages.success(request, 'Group added successfully!')
            log_event(request.user, 'Add Group', form.instance, request=request)
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    else:
        form = GroupForm()
        return JsonResponse({'form': form.as_p()})

@login_required
def edit_group(request, pk):
    group = get_object_or_404(Group, pk=pk)
    if request.method == 'POST':
        form = GroupForm(request.POST, instance=group)
        if form.is_valid():
            task_template = form.save(commit=False)
            task_template.update_by = request.user
            task_template.save()
            messages.success(request, 'Group updated successfully!')
            log_event(request.user, 'Edit Group', form.instance, request=request)
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    else:
        form = GroupForm(instance=group)
        return JsonResponse({'form': form.as_p()})
    
@login_required 
def get_group_info(request, pk): 
    task = get_object_or_404(Group, pk=pk)  
    data = { 
        "name": task.name,
        "permissions": [perm.codename for perm in task.permissions.all()],
    } 
    return JsonResponse(data)
