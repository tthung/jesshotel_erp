from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, Http404
from django_tables2 import RequestConfig
from ssoegw.models import Employee
from ssoegw.tables import EmployeeTable
from ssoegw.forms import EmployeeForm, EmployeeProfileForm
from accounts.logging_utils import log_event

@login_required 
def employee_list(request): 
    table = EmployeeTable(Employee.objects.all()) 
    RequestConfig(request).configure(table) 
    form = EmployeeForm()
    return render(request, 'ssoegw/employee.html', {'table': table, 'form': form})

@login_required
def add_employee_register(request):
    if request.method == 'POST':
        form = EmployeeForm(request.POST)
        if form.is_valid():
            form.save()
            log_event(request.user, 'Add Employee', form.instance, request=request)
            messages.success(request, 'Employee added successfully!')
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    else:
        form = EmployeeForm()
        return JsonResponse({'form': form.as_p()})

@login_required
def edit_employee_register(request, pk):
    task_register = get_object_or_404(Employee, pk=pk)
    if request.method == 'POST':
        form = EmployeeForm(request.POST, instance=task_register)
        if form.is_valid():
            form.save()
            log_event(request.user, 'Edit Employee', form.instance, request=request)
            messages.success(request, 'Task updated successfully!')
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    else:
        form = EmployeeForm(instance=task_register)
        return JsonResponse({'form': form.as_p()})
    
@login_required 
def get_employee_info(request, pk): 
    employee = get_object_or_404(Employee, pk=pk)  
    data = {
        "user": employee.user,
        "phone_number": employee.phone_number,
        "phone_number_verified": employee.phone_number_verified,
        "addresses": employee.addresses,
        "family_name": employee.family_name,
        "given_name": employee.given_name,
        "middle_name": employee.middle_name,
        "nickname": employee.nickname,
        "profile": employee.profile,
        "picture": employee.picture,
        "website": employee.website,
        "gender": employee.gender,
        "birthdate": employee.birthdate,
        "zoneinfo": employee.zoneinfo,
        "locale": employee.locale,
        "updated_at": employee.updated_at,
        "roles": employee.roles,
        "groups": employee.groups,
        "email_aliases": employee.email_aliases,
    } 
    return JsonResponse(data)

@login_required
def update_profile(request):
    try:
        employee = request.user.employee
        if request.user != employee.user:
            raise Http404("You cannot edit this profile.")
    except Employee.DoesNotExist:
        messages.error(request, "Employee profile not found.")
        return redirect("calendarapp:calender")  # Redirect nếu không có Employee liên kết với User

    if request.method == 'POST':
        form = EmployeeProfileForm(request.POST, request.FILES, instance=employee)
        if form.is_valid():
            form.save()
            log_event(request.user, 'Edit Employee', form.instance, request=request)
            messages.success(request, "Your profile has been updated.")
            return redirect("ssoegw:update_profile")  # Redirect lại trang profile sau khi lưu thông tin
    else:
        form = EmployeeProfileForm(instance=employee)

    return render(request, 'ssoegw/update_profile.html', {'form': form, 'employee': employee})