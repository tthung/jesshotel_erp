# task_area.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import Group
from accounts.logging_utils import log_event
from calendarapp.models import LocationPoint
from django.utils.timezone import now

@login_required
def location_point(request):
    location_points = LocationPoint.objects.all()

    return render(request, 'calendarapp/location_point.html', {
        'location_points': location_points,
        'parent': 'pages',
        'segment': 'location_point',
    })

@login_required
def add_location_point(request):
    if request.method == "POST":
        name = request.POST.get('name', '').strip()
        slug = request.POST.get('slug', '').strip()
        active = request.POST.get('active', False) == 'on'  # Fix lỗi checkbox

        if not name:
            messages.error(request, 'Error: Task name is required!')
            return redirect('calendarapp:location_point')

        try:
            # Tạo TaskTemplate mới
            location_point = LocationPoint.objects.create(
                name=name,
                slug=slug,
                active=active,
                created_by=request.user,
                updated_by=request.user,
                created_at=now(),
                updated_at=now()
            )

            # Ghi log sự kiện
            log_event(request.user, 'Add Location Point', location_point, request=request)
            messages.success(request, 'Location point added successfully!')

        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

        return redirect('calendarapp:location_point')

    return redirect('calendarapp:location_point')

@login_required
def edit_location_point(request):
    if request.method == "POST":
        location_point_id = request.POST.get('location_point_id')
        name = request.POST.get('name')
        slug = request.POST.get('slug')
        active = request.POST.get('active', False) == 'on'

        try:
            location_point = LocationPoint.objects.get(id=location_point_id)

            location_point.name = name
            location_point.slug = slug
            location_point.active = active
            location_point.updated_by = request.user
            location_point.updated_at = now()
            location_point.save()

            log_event(request.user, 'Edit Location Point', location_point, request=request)
            messages.success(request, 'Location point updated successfully!')

        except LocationPoint.DoesNotExist:
            messages.error(request, 'Error: Location point not found!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

    return redirect('calendarapp:location_point')

@login_required
def delete_location_point(request, pk):
    location_point = get_object_or_404(LocationPoint, pk=pk)
    location_point.delete()
    log_event(request.user, 'Delete Location Point', location_point, request=request)
    return redirect('calendarapp:location_point')