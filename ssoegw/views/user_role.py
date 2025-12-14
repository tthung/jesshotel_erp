from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django_tables2 import RequestConfig
from ssoegw.models import UserRole
from ssoegw.tables import UserRoleTable
from ssoegw.forms import UserRoleForm
from accounts.logging_utils import log_event
    
@login_required 
def user_role_view(request): 
    table = UserRoleTable(UserRole.objects.all()) 
    RequestConfig(request).configure(table) 
    form = UserRoleForm()
    return render(request, 'ssoegw/user_role.html', {'table': table, 'form': form})

@login_required
def add_user_role(request):
    if request.method == 'POST':
        form = UserRoleForm(request.POST)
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
        form = UserRoleForm()
        return JsonResponse({'form': form.as_p()})

@login_required
def edit_user_role(request, pk):
    address = get_object_or_404(UserRole, pk=pk)
    if request.method == 'POST':
        form = UserRoleForm(request.POST, instance=address)
        if form.is_valid():
            task_template = form.save(commit=False)
            task_template.update_by = request.user
            task_template.save()
            messages.success(request, 'Role updated successfully!')
            log_event(request.user, 'Edit Role', form.instance, request=request)
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    else:
        form = UserRoleForm(instance=address)
        return JsonResponse({'form': form.as_p()})
