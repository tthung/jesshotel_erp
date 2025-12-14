from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from calendarapp.models import TaskTemplate, TaskArea, TaskType, LocationPoint
from accounts.logging_utils import log_event
from django.contrib.auth.models import Group

@login_required
def task_template(request):
    task_template = TaskTemplate.objects.all()
    groups = Group.objects.all()
    location_points = LocationPoint.objects.all()

    # Choices for area and task type (from model)
    task_areas = TaskArea.objects.all()
    task_types = TaskType.objects.all()

    return render(request, 'calendarapp/task_template.html', {
        'task_template': task_template,
        'groups': groups,
        'location_points': location_points,
        'task_areas': task_areas,
        'task_types': task_types,
        'parent': 'pages',
        'segment': 'task_template',
    })

@login_required
def add_task_template(request):
    if request.method == "POST":
        name = request.POST.get('name', '').strip()
        group_id = request.POST.get('default_group')
        location_point_id = request.POST.get('location_point')
        area_id = request.POST.get('area')
        task_type_id = request.POST.get('task_type')
        active = request.POST.get('active', False) == 'on'  # Fix lỗi checkbox

        if not name:
            messages.error(request, 'Error: Task name is required!')
            return redirect('calendarapp:task_template')

        if not group_id:
            messages.error(request, 'Error: Group is required!')
            return redirect('calendarapp:task_template')

        try:
            group = Group.objects.get(id=group_id)
            location_point = LocationPoint.objects.get(id=location_point_id) if location_point_id else None
            task_type = TaskType.objects.get(id=task_type_id) if task_type_id else None
            area = TaskArea.objects.get(id=area_id) if area_id else None

            # Tạo TaskTemplate mới
            task_template = TaskTemplate.objects.create(
                name=name,
                default_group=group,
                location_point=location_point,
                area=area,
                task_type=task_type,
                active=active,
                created_by=request.user,
                updated_by=request.user
            )

            # Ghi log sự kiện
            log_event(request.user, 'Add Task Template', task_template, request=request)
            messages.success(request, 'Task template added successfully!')

        except Group.DoesNotExist:
            messages.error(request, 'Error: Group not found!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

        return redirect('calendarapp:task_template')

    return redirect('calendarapp:task_template')

@login_required
def edit_task_template(request):
    if request.method == "POST":
        task_id = request.POST.get('task_id')
        name = request.POST.get('name')
        group_id = request.POST.get('default_group')
        location_point_id = request.POST.get('location_point')
        area_id = request.POST.get('area')
        task_type_id = request.POST.get('task_type')
        active = request.POST.get('active', False) == 'on'

        try:
            task = TaskTemplate.objects.get(id=task_id)
            group = Group.objects.get(id=group_id)
            location_point = LocationPoint.objects.get(id=location_point_id) if location_point_id else None
            task_type = TaskType.objects.get(id=task_type_id) if task_type_id else None
            area = TaskArea.objects.get(id=area_id) if area_id else None

            task.name = name
            task.default_group = group
            task.location_point = location_point
            task.area = area
            task.task_type = task_type
            task.active = active
            task.updated_by = request.user
            task.save()

            log_event(request.user, 'Edit Task Template', task, request=request)
            messages.success(request, 'Task updated successfully!')

        except TaskTemplate.DoesNotExist:
            messages.error(request, 'Error: Task not found!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

    return redirect('calendarapp:task_template')

@login_required
def delete_task_template(request, pk):
    task_template = get_object_or_404(TaskTemplate, pk=pk)
    task_template.delete()
    log_event(request.user, 'Delete Task Template', task_template, request=request)
    return redirect('calendarapp:task_template')