from django.shortcuts import redirect
from django.contrib.auth import logout
from accounts.models import UserToken


def signout(request):
    # Xóa thông tin token và user_info khỏi session
    request.session.pop('access_token', None)
    request.session.pop('userinfo', None)
    UserToken.objects.filter(user=request.user).delete()
    logout(request)
    # Nếu cần, điều hướng về trang đăng nhập
    return redirect("ssoegw:login")