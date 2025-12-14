from django.forms import Form, ModelForm, DateInput, TimeInput, TextInput, Textarea, Select, CharField, PasswordInput, EmailInput, CheckboxInput
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password
from accounts.models import User
from django.contrib.auth.forms import AdminPasswordChangeForm
    
class CustomPasswordChangeForm(Form):
    new_password = CharField(
        label="New Password",
        widget=PasswordInput(attrs={'class': 'w-full px-3 py-2 border rounded-lg mb-4'}),
        min_length=8,  # Tùy chọn: đặt yêu cầu tối thiểu cho mật khẩu
    )
    new_password2 = CharField(
        label="Confirm New Password",
        widget=PasswordInput(attrs={'class': 'w-full px-3 py-2 border rounded-lg mb-4'}),
    )

    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get("new_password")
        new_password2 = cleaned_data.get("new_password2")

        if new_password and new_password2 and new_password != new_password2:
            raise ValidationError("The two password fields didn’t match.")
        return cleaned_data
    
class CustomAdminPasswordChangeForm(AdminPasswordChangeForm):
    def __init__(self, user, *args, **kwargs):
        super().__init__(user, *args, **kwargs)
        # Tùy chỉnh thuộc tính của các field
        self.fields['password1'].widget.attrs.update({
            'class': 'w-full px-3 py-2 border rounded-lg mb-4',
            'placeholder': 'Enter new password',
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'w-full px-3 py-2 border rounded-lg mb-4',
            'placeholder': 'Confirm new password',
        })
        # Thay đổi label nếu muốn
        self.fields['password1'].label = "New Password"
        self.fields['password2'].label = "Confirm New Password"

    def clean_password1(self):
        # Ví dụ: Thêm validation tùy chỉnh cho password1
        password1 = self.cleaned_data.get('password1')
        if len(password1) < 8:
            raise ValidationError("Password must be at least 8 characters long.")
        return password1

    def clean(self):
        # Tùy chỉnh validation chung
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise ValidationError("Passwords do not match.")
        return cleaned_data
    
class SignInForm(Form):
    username_or_email = CharField(
        label="Username or Email",
        widget=TextInput(attrs={"class": "w-full px-3 py-2 border rounded-lg mb-4"})
    )
    password = CharField(
        widget=PasswordInput(attrs={"class": "w-full px-3 py-2 border rounded-lg mb-4"})
    )

class SignUpForm(ModelForm):
    username = CharField(
        label="Username",
        widget=TextInput(attrs={"class": "w-full px-3 py-2 border rounded-lg mb-4"}),
    )
    name = CharField(
        label="Full Name",
        widget=TextInput(attrs={"class": "w-full px-3 py-2 border rounded-lg mb-4"}),
    )
    password1 = CharField(
        label="Password",
        widget= PasswordInput(attrs={"class": "w-full px-3 py-2 border rounded-lg mb-4"}),
        validators=[validate_password],
    )
    password2 = CharField(
        label="Confirm Password",
        widget= PasswordInput(attrs={"class": "w-full px-3 py-2 border rounded-lg mb-4"}),
    )

    class Meta:
        model = User
        fields = ["username", "name", "email"]
        widgets = {
            "email": EmailInput(attrs={"class": "w-full px-3 py-2 border rounded-lg mb-4"}),
        }

    def clean_password2(self):
        """Kiểm tra mật khẩu xác nhận khớp với mật khẩu đầu tiên"""
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise ValidationError("Passwords do not match!")
        return password2

    def save(self, commit=True):
        """Lưu thông tin người dùng và mã hóa mật khẩu"""
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user

class UserForm(ModelForm):
    class Meta:
        model = User
        fields = ['username', 'name', 'email', 'is_superuser', 'is_manager', 'is_staff', 'is_active']
        widgets = {
            "username": TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter username"
                },
            ),
            "name": TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter name"
                }
            ),
            "email": EmailInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter email"
                }
            ),
            "is_superuser": CheckboxInput(
                attrs={
                    "class": "form-check-label"
                }
            ),
            "is_manager": CheckboxInput(
                attrs={
                    "class": "form-check-label"
                }
            ),
            "is_staff": CheckboxInput(
                attrs={
                    "class": "form-check-label"
                }
            ),
            "is_active": CheckboxInput(
                attrs={
                    "class": "form-check-label"
                }
            ),
        }
