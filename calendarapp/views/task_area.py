# task_area.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import Group
from accounts.logging_utils import log_event
from calendarapp.models import TaskArea, LocationPoint
from django.utils.timezone import now

@login_required
def task_area(request):
    task_areas = TaskArea.objects.all()
    groups = Group.objects.all()
    locations = LocationPoint.objects.all()

    return render(request, 'calendarapp/task_area.html', {
        'task_areas': task_areas,
        'groups': groups,
        'locations': locations,
        'parent': 'pages',
        'segment': 'task_area',
    })

@login_required
def add_task_area(request):
    if request.method == "POST":
        name = request.POST.get('name', '').strip()
        group_id = request.POST.get('group')
        location_id = request.POST.get('location')
        description = request.POST.get('description')
        active = request.POST.get('active', False) == 'on'  # Fix lỗi checkbox

        if not name:
            messages.error(request, 'Error: Task name is required!')
            return redirect('calendarapp:task_area')

        if not group_id:
            messages.error(request, 'Error: Group is required!')
            return redirect('calendarapp:task_area')

        try:
            group = Group.objects.get(id=group_id)
            location = LocationPoint.objects.get(id=location_id)

            # Tạo TaskTemplate mới
            task_area = TaskArea.objects.create(
                name=name,
                group=group,
                location_point=location,
                description=description,
                active=active,
                created_by=request.user,
                updated_by=request.user,
                created_at=now(),
                updated_at=now()
            )

            # Ghi log sự kiện
            log_event(request.user, 'Add Task Area', task_area, request=request)
            messages.success(request, 'Task area added successfully!')

        except Group.DoesNotExist:
            messages.error(request, 'Error: Group not found!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

        return redirect('calendarapp:task_area')

    return redirect('calendarapp:task_area')

@login_required
def edit_task_area(request):
    if request.method == "POST":
        task_id = request.POST.get('task_id')
        name = request.POST.get('name')
        group_id = request.POST.get('group')
        location_id = request.POST.get('location')
        description = request.POST.get('description')
        active = request.POST.get('active', False) == 'on'

        try:
            task = TaskArea.objects.get(id=task_id)
            group = Group.objects.get(id=group_id)
            location = LocationPoint.objects.get(id=location_id)

            task.name = name
            task.group = group
            task.location_point = location
            task.description = description
            task.active = active
            task.updated_by = request.user
            task.updated_at = now()
            task.save()

            log_event(request.user, 'Edit Task Area', task, request=request)
            messages.success(request, 'Task area updated successfully!')

        except TaskArea.DoesNotExist:
            messages.error(request, 'Error: Task area not found!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

    return redirect('calendarapp:task_area')

@login_required
def delete_task_area(request, pk):
    task_area = get_object_or_404(TaskArea, pk=pk)
    task_area.delete()
    log_event(request.user, 'Delete Task Area', task_area, request=request)
    return redirect('calendarapp:task_area')