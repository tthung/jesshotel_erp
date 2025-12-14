from django.urls import path
from information import views

app_name = 'information'

urlpatterns = [
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('dashboard-data-api/', views.dashboard_data_api, name='dashboard_data_api'),
    path('dashboard-weekly-summary-api/', views.dashboard_weekly_summary_api, name='dashboard_weekly_summary_api'),
    path('export-weekly-summary-csv/', views.export_weekly_summary_csv, name='export_weekly_summary_csv'),
    path('total-task-manager/', views.total_task_manager, name='total_task_manager'),
    path('export-task-report-csv/', views.export_task_report_csv, name='export_task_report_csv'),
    path("cleaning-control/", views.cleaning_control_view, name="cleaning_control"),
    path("hotel-status-update/", views.hotel_status_update, name="hotel_status_update"),
    path("cleaning-control/update/", views.cleaning_control_update, name="cleaning_control_update"),
    path("cleaning-send-alert/", views.cleaning_send_alert, name="cleaning_send_alert"),
    path("cleaning-control/list", views.cleaning_control_list, name="cleaning_control_list"),
    path("fetch-user-stats/", views.fetch_user_stats, name="fetch_user_stats"),
    path("hotel-status-list/", views.hotel_status_list, name="hotel_status_list"),
    path("area-clean/", views.area_clean, name="area_clean"),
    path("area-clean/add/", views.add_area_clean, name="add_area_clean"),
    path("area-clean/edit/", views.edit_area_clean, name="edit_area_clean"),
    path("room-clean/", views.room_clean, name="room_clean"),
    path("room-clean/add/", views.add_room_clean, name="add_room_clean"),
    path("room-clean/edit/", views.edit_room_clean, name="edit_room_clean"),
]