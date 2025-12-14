from django.contrib import admin
from calendarapp import models


@admin.register(models.Event)
class EventAdmin(admin.ModelAdmin):
    model = models.Event
    list_display = [
        "id",
        "is_active",
        "is_deleted",
        "created_at",
        "updated_at",
    ]
    list_filter = ["is_active", "is_deleted"]
    search_fields = ["id"]


@admin.register(models.EventMember)
class EventMemberAdmin(admin.ModelAdmin):
    model = models.EventMember
    list_display = ["id", "event", "created_at", "updated_at"]
    list_filter = ["event"]


@admin.register(models.LocationIdentify)
class LocationIdentifyAdmin(admin.ModelAdmin):
    model = models.LocationIdentify
    list_display = [
        "id", 
        "name", 
        "client_ip", 
        "ssid", 
        "bssid", 
        "default_gateway", 
        "updated_at", 
        "update_by"
    ]
    list_filter = ["name"]
    search_fields = ["name"]

