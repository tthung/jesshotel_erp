from django.urls import path
from ssoegw import views

app_name = "ssoegw"


urlpatterns = [
    path("login/", views.login_egroupware, name="login"),
    path("auth/callback/", views.auth_callback, name="callback"),
    path("employee/", views.employee_list, name="employee"),
    path("add-employee-register/", views.add_employee_register, name="add_employee_register"),
    path("edit-employee-register/<int:pk>/", views.edit_employee_register, name="edit_employee_register"),
    path("get-employee-info/<int:pk>/", views.get_employee_info, name="get_employee_info"),
    path("update-profile/", views.update_profile, name="update_profile"),
    path("group/", views.group_view, name="group"),
    path("add-group/", views.add_group, name="add_group"),
    path("edit-group/<int:pk>/", views.edit_group, name="edit_group"),
    path("get-group-info/<int:pk>/", views.get_group_info, name="get_group_info"),
    path("infolog/", views.infolog_list, name="infolog_list"),
    path("add-infolog-register/", views.add_infolog_register, name="add_infolog_register"),
    path("edit-infolog-register/<str:infolog_id>/", views.edit_infolog_register, name="edit_infolog_register"),
    path("get-infolog-info/<int:pk>/", views.get_infolog_info, name="get_infolog_info"),
    path("create-infolog-link/", views.create_infolog_link, name="create_infolog_link"),
    path("decode-token/", views.decode_token, name="decode_token"),
    path("password-confirm/", views.password_confirm, name="password_confirm"),
    path('address/', views.address_view, name='address'),
    path('add-address/', views.add_address, name='add_address'),
    path('edit-address/<int:pk>/', views.edit_address, name='edit_address'),
    path('user-role/', views.user_role_view, name='user_role'),
    path('add-user-role/', views.add_user_role, name='add_role'),
    path('edit-user-role/<int:pk>/', views.edit_user_role, name='edit_user_role'),
    path('email-alias/', views.email_alias_view, name='email_alias'),
    path('add-email-alias/', views.add_email_alias, name='add_email_alias'),
    path('edit-email-alias/<int:pk>/', views.edit_email_alias, name='edit_email_alias'),
    path('infolog-links-list/', views.infolog_links_list, name='infolog_links_list'),
]
