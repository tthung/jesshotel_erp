"""eventcalendar URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/3.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from .views import DashboardView, MembersInGroupView, save_push_subscription
from calendarapp.views import qr_open_or_create_task, qr_open_or_create_task_legacy
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", DashboardView.as_view(), name="dashboard"),
    path("members-in-group/", MembersInGroupView.as_view(), name="members_in_group"),
    path("calendarapp/", include("calendarapp.urls")),
    path('kp47/<str:code>/', qr_open_or_create_task_legacy, name='qr_open_or_create_task_legacy'),
    path("accounts/", include("accounts.urls", namespace="accounts")),
    path("api/", include("api.urls", namespace="api")),
    path("nem/", include("nem.urls", namespace="nem")),
    path('ssoegw/', include('ssoegw.urls', namespace='ssoegw')),
    path('checktime/', include('checktime.urls', namespace='checktime')),
    path('information/', include('information.urls', namespace='information')),
    path("kanban/", include("kanban.urls", namespace="kanban")),
    path("webpush/", include("webpush.urls")),
    path('webpush/save_information/', save_push_subscription, name='save_push_subscription'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)