from django.urls import path
from accounts import views

app_name = "accounts"


urlpatterns = [
    path("signup/", views.SignUpView.as_view(), name="signup"),
    path("signin/", views.SignInView.as_view(), name="signin"),
    path("signout/", views.signout, name="signout"),
    path("user/", views.user_list, name="user"),
    path("password-change/", views.password_change, name="password_change"),
    path("password-change-done/", views.password_change_done, name="password_change_done"),
    path('add-user-register/', views.add_user_register, name='add_user_register'),
    path('edit-user-register/<int:pk>/', views.edit_user_register, name='edit_user_register'),
    path('get-user-info/<int:pk>/', views.get_user_info, name='get_user_info'),
    path('event-log/', views.event_log_list, name='event_log'),
]
