# accounts/views/password_change.py
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from accounts.forms import CustomPasswordChangeForm

@login_required
def password_change(request):
    if request.method == 'POST':
        form = CustomPasswordChangeForm(request.POST)  # Không cần truyền request.user
        if form.is_valid():
            # Lấy user hiện tại và cập nhật mật khẩu
            user = request.user
            user.set_password(form.cleaned_data['new_password'])
            user.save()
            # Cập nhật session để không đăng xuất user sau khi đổi mật khẩu
            update_session_auth_hash(request, user)
            return redirect('accounts:password_change_done')
    else:
        form = CustomPasswordChangeForm()
    
    context = {
        'form': form
    }
    return render(request, 'accounts/password_change.html', context)

@login_required
def password_change_done(request):
    return render(request, 'accounts/password_change_done.html')
