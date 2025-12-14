from django.views.generic import View
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from accounts.forms import SignInForm
from django.contrib.auth.models import User  # Chú ý rằng bạn cần kiểm tra model User của bạn có dùng AbstractUser hay không
from django.db.models import Q  # Sử dụng Q để tìm kiếm email hoặc username
from django.contrib.auth import get_user_model

User = get_user_model()

class SignInView(View):
    """ User login view """

    template_name = "accounts/signin.html"
    form_class = SignInForm

    def get(self, request, *args, **kwargs):
        forms = self.form_class()
        # Lấy giá trị `next` từ query string hoặc mặc định là trang calendar
        next_url = request.GET.get("next", "calendarapp:calendar")
        context = {"form": forms, "next": next_url}
        return render(request, self.template_name, context)

    def post(self, request, *args, **kwargs):
        forms = self.form_class(request.POST)
        if forms.is_valid():
            username_or_email = forms.cleaned_data["username_or_email"]
            password = forms.cleaned_data["password"]

            # Xác thực người dùng thông qua username hoặc email
            user = User.objects.filter(
                Q(username=username_or_email) | Q(email=username_or_email)
            ).first()

            if user:
                # Xác thực mật khẩu người dùng
                user = authenticate(request, username=user.username, password=password)
                if user is not None:
                    login(request, user)
                    # Lấy giá trị `next` từ query string hoặc mặc định là trang calendar
                    next_url = request.GET.get("next", "calendarapp:calendar")
                    return redirect(next_url)
        
        context = {"form": forms, "error": "Invalid username/email or password"}
        return render(request, self.template_name, context)

