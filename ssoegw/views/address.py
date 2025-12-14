from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django_tables2 import RequestConfig
from ssoegw.models import Address
from ssoegw.tables import AddressTable
from ssoegw.forms import AddressForm
from accounts.logging_utils import log_event
    
@login_required 
def address_view(request): 
    table = AddressTable(Address.objects.all()) 
    RequestConfig(request).configure(table) 
    form = AddressForm()
    return render(request, 'ssoegw/address.html', {'table': table, 'form': form})

@login_required
def add_address(request):
    if request.method == 'POST':
        form = AddressForm(request.POST)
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
        form = AddressForm()
        return JsonResponse({'form': form.as_p()})

@login_required
def edit_address(request, pk):
    address = get_object_or_404(Address, pk=pk)
    if request.method == 'POST':
        form = AddressForm(request.POST, instance=address)
        if form.is_valid():
            task_template = form.save(commit=False)
            task_template.update_by = request.user
            task_template.save()
            messages.success(request, 'Group updated successfully!')
            log_event(request.user, 'Add Group', form.instance, request=request)
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    else:
        form = AddressForm(instance=address)
        return JsonResponse({'form': form.as_p()})
