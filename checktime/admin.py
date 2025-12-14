from django.contrib import admin
from checktime import models

# Register your models here.
@admin.register(models.CheckTime)
class CheckTimeAdmin(admin.ModelAdmin):
    model = models.CheckTime
    list_display = [
        "id",
        "user",
        "name",
        "is_check",
        "status",
        "datetime",
        "active",
        "log",
    ]
    list_filter = ["datetime", "active", "user"]
    search_fields = ["name"]