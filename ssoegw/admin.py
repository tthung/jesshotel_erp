from django.contrib import admin
from ssoegw import models

# Register your models here.
@admin.register(models.Employee)
class EmployeeAdmin(admin.ModelAdmin):
    model = models.Employee
    list_display = [
        "id",
        "user",
        "email_verified",
        "phone_number",
        "phone_number_verified",
        "display_addresses",
        "family_name",
        "given_name",
        "middle_name",
        "nickname",
        "profile",
        "picture",
        "website",
        "gender",
        "birthdate",
        "zoneinfo",
        "locale",
        "updated_at",
        "display_roles",
        "display_groups",
        "display_email_aliases",
    ]
    search_fields = ["given_name", "family_name", "middle_name"]

    def display_roles(self, obj):
        return ", ".join([role.name if role.name else "N/A" for role in obj.roles.all()])
    display_roles.short_description = "Roles"

    def display_groups(self, obj):
        return ", ".join([group.name if group.name else "N/A" for group in obj.groups.all()])
    display_groups.short_description = "Groups"

    def display_addresses(self, obj):
        return ", ".join([address.country if address.country else "N/A" for address in obj.addresses.all()])
    display_addresses.short_description = "Addresses"


    def display_email_aliases(self, obj):
        return ", ".join([alias.alias if alias.alias else "N/A" for alias in obj.email_aliases.all()])
    display_email_aliases.short_description = "Email Aliases"

@admin.register(models.UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    model = models.UserRole
    list_display = ["name", "description"]
    search_fields = ["name"]