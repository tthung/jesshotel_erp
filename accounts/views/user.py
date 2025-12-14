from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django_tables2 import RequestConfig
from accounts.models import User, UserToken
from accounts.tables import UserTable
from accounts.forms import UserForm

@login_required 
def user_list(request): 
    table = UserTable(User.objects.all()) 
    RequestConfig(request).configure(table) 
    form = UserForm()
    return render(request, 'accounts/user.html', {'table': table, 'form': form})

def get_access_token(user):
    token = UserToken.objects.filter(user=user).first()
    if not token:
        raise ValueError("No token found for the user")
    if token.is_expired():
        raise ValueError("Token has expired")
    return token.access_token

@login_required
def add_user_register(request):
    if request.method == 'POST':
        form = UserForm(request.POST)
        if form.is_valid():
            form.save()
            log_event(request.user, 'Add User', form.instance, request=request)
            messages.success(request, 'User added successfully!')
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    else:
        form = UserForm()
        return JsonResponse({'form': form.as_p()})

@login_required
def edit_user_register(request, pk):
    user = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        form = UserForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            log_event(request.user, 'Edit User', form.instance, request=request)
            messages.success(request, 'User updated successfully!')
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    else:
        form = UserForm(instance=user)
        return JsonResponse({'form': form.as_p()})
    
@login_required 
def get_user_info(request, pk): 
    user = get_object_or_404(User, pk=pk)  
    data = {
        'id': user.id,
        'username': user.username,
        'name': user.name,
        'email': user.email,
        'group': user.groups,
        'is_superuser': user.is_superuser,
        'is_manager': user.is_manager,
        'is_staff': user.is_staff,
        'is_active': user.is_active,
        'date_joined': user.date_joined.strftime('%Y-%m-%d %H:%M:%S'),
        'last_updated': user.last_updated.strftime('%Y-%m-%d %H:%M:%S'),
        'last_login': user.last_login.strftime('%Y-%m-%d %H:%M:%S'),
    } 
    return JsonResponse(data)

