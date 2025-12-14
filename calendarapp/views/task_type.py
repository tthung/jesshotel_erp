from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from calendarapp.models import TaskType, LocationPoint
from accounts.logging_utils import log_event
from django.contrib.auth.models import Group
from django.utils.timezone import now

@login_required
def task_type(request):
    task_types = TaskType.objects.all()
    groups = Group.objects.all()
    location_points = LocationPoint.objects.all()

    return render(request, 'calendarapp/task_type.html', {
        'task_types': task_types,
        'groups': groups,
        'location_points': location_points,
        'parent': 'pages',
        'segment': 'task_type',
    })

@login_required
def add_task_type(request):
    if request.method == "POST":
        name = request.POST.get('name', '').strip()
        group_id = request.POST.get('group')
        location_point_id = request.POST.get('location_point')
        description = request.POST.get('description')
        active = request.POST.get('active', False) == 'on'  # Fix lỗi checkbox

        if not name:
            messages.error(request, 'Error: Task name is required!')
            return redirect('calendarapp:task_type')

        if not group_id:
            messages.error(request, 'Error: Group is required!')
            return redirect('calendarapp:task_type')

        try:
            group = Group.objects.get(id=group_id)
            location_point = LocationPoint.objects.get(id=location_point_id)

            # Tạo TaskTemplate mới
            task_type = TaskType.objects.create(
                name=name,
                group=group,
                location_point=location_point,
                description=description,
                active=active,
                created_by=request.user,
                updated_by=request.user,
                created_at=now(),
                updated_at=now()
            )

            # Ghi log sự kiện
            log_event(request.user, 'Add Task Type', task_type, request=request)
            messages.success(request, 'Task type added successfully!')

        except Group.DoesNotExist:
            messages.error(request, 'Error: Group not found!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

        return redirect('calendarapp:task_type')

    return redirect('calendarapp:task_type')

@login_required
def edit_task_type(request):
    if request.method == "POST":
        task_id = request.POST.get('task_id')
        name = request.POST.get('name')
        group_id = request.POST.get('group')
        location_point_id = request.POST.get('location_point')
        description = request.POST.get('description')
        active = request.POST.get('active', False) == 'on'

        try:
            task = TaskType.objects.get(id=task_id)
            group = Group.objects.get(id=group_id)
            location_point = LocationPoint.objects.get(id=location_point_id)

            task.name = name
            task.group = group
            task.location_point = location_point
            task.description = description
            task.active = active
            task.updated_by = request.user
            task.updated_at = now()
            task.save()

            log_event(request.user, 'Edit Task Type', task, request=request)
            messages.success(request, 'Task type updated successfully!')

        except TaskType.DoesNotExist:
            messages.error(request, 'Error: Task type not found!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

    return redirect('calendarapp:task_type')

@login_required
def delete_task_type(request, pk):
    task_type = get_object_or_404(TaskType, pk=pk)
    task_type.delete()
    log_event(request.user, 'Delete Task Type', task_type, request=request)
    return redirect('calendarapp:task_type')