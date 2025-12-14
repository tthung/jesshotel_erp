from django.shortcuts import render, redirect
from django.urls import reverse
from accounts.models.user import User
from ssoegw.models.employee import Employee
from django.contrib.auth import login
from django.http import JsonResponse


def password_confirm(request):
    if request.method == 'POST':
        password = request.POST.get('password')
        if not password:
            return render(request, 'accounts/password_input.html', {'error': 'Password is required'})

        # Lấy thông tin user từ session
        user_info = request.session.get('temp_user_info')
        if not user_info:
            return JsonResponse({'error': 'Session expired. Please login again.'}, status=400)

        username = user_info['username']
        email = user_info['email']
        name = user_info['name']

        # Tạo hoặc cập nhật User
        user, created = User.objects.update_or_create(
            username=username,
            email=email,
            defaults={
                'name': name,
                'is_active': True,
            }
        )

        # Cập nhật mật khẩu
        user.set_password(password)
        user.save()

        # Cập nhật Employee
        Employee.objects.update_or_create(
            user=user,
            defaults={
                'phone_number': user_info.get('phone_number', ''),
                'phone_number_verified': user_info.get('phone_number_verified', False),
                'address': user_info.get('address', {}),
                'family_name': user_info.get('family_name', ''),
                'given_name': user_info.get('given_name', ''),
                'middle_name': user_info.get('middle_name', ''),
                'nickname': user_info.get('nickname', ''),
                'profile': user_info.get('profile', ''),
                'picture': user_info.get('picture', ''),
                'website': user_info.get('website', ''),
                'gender': user_info.get('gender', ''),
                'birthdate': user_info.get('birthdate', None),
                'zoneinfo': user_info.get('zoneinfo', ''),
                'locale': user_info.get('locale', ''),
                'updated_at': user_info.get('updated_at', None),
                'roles': user_info.get('roles', []),
                'groups': user_info.get('groups', []),
                'email_aliases': user_info.get('email_aliases', []),
            }
        )

        # Xóa thông tin tạm thời khỏi session
        del request.session['temp_user_info']

        # Đăng nhập người dùng
        login(request, user)

        return redirect(reverse('calendarapp:calendar'))

    return render(request, 'accounts/password_input.html')

