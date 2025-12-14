from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from django.contrib import messages
from django_tables2 import RequestConfig
from calendarapp.models import LocationIdentify
from calendarapp.forms import LocationIdentifyForm
from calendarapp.tables import LocationIdentifyTable
from accounts.logging_utils import log_event

@login_required
def location_identify(request):
    table = LocationIdentifyTable(LocationIdentify.objects.all())
    RequestConfig(request).configure(table)
    form = LocationIdentifyForm()
    return render(request, 'calendarapp/location.html', {'table': table, 'form': form})

@login_required
def add_location(request):
    if request.method == 'POST':
        form = LocationIdentifyForm(request.POST)
        if form.is_valid():
            location_identify = form.save(commit=False)
            location_identify.update_by = request.user  # Gán người tạo
            location_identify.save()
            log_event(request.user, 'Add Location', form.instance, request=request)
            messages.success(request, 'Location added successfully!')
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    else:
        form = LocationIdentifyForm()
        return JsonResponse({'form': form.as_p()})

@login_required
def edit_location(request, pk):
    location = get_object_or_404(LocationIdentify, pk=pk)
    if request.method == 'POST':
        form = LocationIdentifyForm(request.POST, instance=location)
        if form.is_valid():
            location_identify = form.save(commit=False)
            location_identify.update_by = request.user  # Gán người tạo
            location_identify.save()
            log_event(request.user, 'Add Location', form.instance, request=request)
            messages.success(request, 'Location updated successfully!')
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    else:
        form = LocationIdentifyForm(instance=location)
        return JsonResponse({'form': form.as_p()})

@login_required
def get_location_details(request, pk):
    location = get_object_or_404(LocationIdentify, pk=pk)
    data = {
        'name': location.name,
    }
    return JsonResponse(data)

