from django.urls import path
from checktime import views

app_name = "checktime"


urlpatterns = [
    path("checkin/", views.checkin_view, name="checkin"),
    path("checkout/", views.checkout_view, name="checkout"),
    path('working-hours/', views.working_hours, name='working_hours'),
    path('get-user-events/', views.get_user_events, name='get_user_events'),
    path('add-checktime/', views.add_checktime, name='add_checktime'),
    path('employees-working-today/', views.employees_working_today, name='employees_working_today'),
    path('salary-calculation-view/', views.salary_calculation_view, name='salary_calculation_view'),
    path('update-salary/', views.update_salary, name='update_salary'),
    path('pending-approve/', views.pending_approve, name='pending_approve'),
    path('action-approve/', views.action_approve, name='action_approve'),
]