from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.utils.timezone import now
from django.contrib import messages
from django.db.models import Q
from datetime import datetime
from django.contrib.auth.models import Group
from accounts.logging_utils import log_event
from calendarapp.models import ShiftTemplate

@login_required
def shift_template(request):
    user = request.user

    # Superuser được xem toàn bộ
    if user.is_superuser:
        shift_templates = ShiftTemplate.objects.all()
        groups = Group.objects.all()

    else:
        # Lấy group từ user hoặc từ employee nếu có
        user_groups = user.groups.all()
        if not user_groups.exists() and hasattr(user, 'employee'):
            user_groups = user.employee.groups.all()

        # Nếu là manager (cờ custom `is_manager`), giới hạn theo group
        if user.is_manager:
            shift_templates = ShiftTemplate.objects.filter(group__in=user_groups)
            groups = user_groups
        else:
            # Người dùng thường, cũng chỉ xem được group của mình
            shift_templates = ShiftTemplate.objects.filter(group__in=user_groups)
            groups = user_groups

        # Nếu user không thuộc group nào
        if not user_groups.exists():
            messages.warning(request, "You don't have any group.")
            return render(request, 'calendarapp/shift_template.html', {
                'shift_templates': [],
                'groups': [],
                'search_query': '',
                'page_number': 1,
                'per_page': 50,
                'parent': 'pages',
                'segment': 'shift_template',
            })

    # Tìm kiếm
    search_query = request.GET.get("search", "").strip()
    if search_query:
        shift_templates = shift_templates.filter(
            Q(id__icontains=search_query) |
            Q(name__icontains=search_query) |
            Q(start__icontains=search_query) |
            Q(end__icontains=search_query)
        )

    shift_templates = shift_templates.order_by('name')

    # Phân trang
    page_number = request.GET.get("page", 1)
    paginator = Paginator(shift_templates, 50)
    page_obj = paginator.get_page(page_number)

    return render(request, 'calendarapp/shift_template.html', {
        'shift_templates': page_obj,
        'groups': groups,
        'search_query': search_query,
        'page_number': page_number,
        'per_page': 50,
        'parent': 'pages',
        'segment': 'shift_template',
    })

@login_required
def add_shift_template(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        group_id = request.POST.get('group')
        start = request.POST.get('start', '').strip()
        end = request.POST.get('end', '').strip()
        is_night_shift = request.POST.get('is_night_shift', False) == 'on'
        active = request.POST.get('active', False) == 'on'
        
        if not name:
            messages.error(request, 'Error: Name is required!')
            return redirect('calendarapp:shift_template')
        
        if not group_id:
            messages.error(request, 'Error: Group is required!')
            return redirect('calendarapp:shift_template')
        
        if not start or not end:
            messages.error(request, 'Error: Start and End time are required!')
            return redirect('calendarapp:shift_template')
        
        try:
            group = Group.objects.get(id=group_id)
        except Group.DoesNotExist:
            messages.error(request, 'Error: Selected group does not exist!')
            return redirect('calendarapp:shift_template')
        
        # ⚠️ Kiểm tra quyền của user
        user = request.user
        if not user.is_superuser:
            allowed_groups = user.groups.all()
            if not allowed_groups.exists() and hasattr(user, 'employee'):
                allowed_groups = user.employee.groups.all()
            if group not in allowed_groups:
                messages.error(request, 'You do not have permission to create shifts for this group.')
                return redirect('calendarapp:shift_template')

        try:
            start_time = datetime.strptime(start, '%H:%M').time()
            end_time = datetime.strptime(end, '%H:%M').time()
            
            if start_time >= end_time:
                if is_night_shift == True:
                    shift_template = ShiftTemplate.objects.create(
                    name=name,
                    group=group,
                    start=start_time,
                    end=end_time,
                    is_night_shift=is_night_shift,
                    active=active,
                    creator=request.user,
                    updated_by=request.user
                    )
                    
                    log_event(request.user, 'Add Shift', shift_template, request=request)
                    messages.success(request, 'Shift added successfully!')
                    return redirect('calendarapp:shift_template')
                else:
                    messages.error(request, 'Error: Please check the time or the night shift!')
                    return redirect('calendarapp:shift_template')
            
            shift_template = ShiftTemplate.objects.create(
                name=name,
                group=group,
                start=start_time,
                end=end_time,
                is_night_shift=is_night_shift,
                active=active,
                creator=request.user,
                updated_by=request.user
            )
            
            
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
            
        return redirect('calendarapp:shift_template')

@login_required
def edit_shift_template(request):
    if request.method == "POST":
        shift_id = request.POST.get('shift_id')
        name = request.POST.get('name')
        group_id = request.POST.get('group')
        start = request.POST.get('start')
        end = request.POST.get('end')
        is_night_shift = request.POST.get('is_night_shift', False) == 'on'
        active = request.POST.get('active', False) == 'on'

        try:
            shift_template = ShiftTemplate.objects.get(id=shift_id)
        except ShiftTemplate.DoesNotExist:
            messages.error(request, 'Error: Shift not found!')
            return redirect('calendarapp:shift_template')

        try:
            group = Group.objects.get(id=group_id)
        except Group.DoesNotExist:
            messages.error(request, 'Error: Selected group does not exist!')
            return redirect('calendarapp:shift_template')
        
        # ⚠️ Kiểm tra quyền của user
        user = request.user
        if not user.is_superuser:
            allowed_groups = user.groups.all()
            if not allowed_groups.exists() and hasattr(user, 'employee'):
                allowed_groups = user.employee.groups.all()
            if group not in allowed_groups:
                messages.error(request, 'You do not have permission to create shifts for this group.')
                return redirect('calendarapp:shift_template')
        
        try:
            start_time = datetime.strptime(start, '%H:%M').time()
            end_time = datetime.strptime(end, '%H:%M').time()
            if start_time >= end_time:
                if is_night_shift == True:
                    shift_template.name = name
                    shift_template.group = group
                    shift_template.start = start_time
                    shift_template.end = end_time
                    shift_template.is_night_shift = is_night_shift
                    shift_template.active = active
                    shift_template.updated_by = request.user
                    shift_template.updated_at = now()
                    shift_template.save()

                    log_event(request.user, 'Edit Shift', shift_template, request=request)            
                    messages.success(request, 'Shift updated successfully!')
                    return redirect('calendarapp:shift_template')
                else:
                    messages.error(request, 'Error: Please check the time or the night shift!')
                    return redirect('calendarapp:shift_template')
            
            shift_template.name = name
            shift_template.group = group
            shift_template.start = start_time
            shift_template.end = end_time
            shift_template.is_night_shift = is_night_shift
            shift_template.active = active
            shift_template.updated_by = request.user
            shift_template.updated_at = now()
            shift_template.save()

            log_event(request.user, 'Edit Shift', shift_template, request=request)            
            messages.success(request, 'Shift updated successfully!')

        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

        return redirect('calendarapp:shift_template')