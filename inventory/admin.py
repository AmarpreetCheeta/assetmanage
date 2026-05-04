from django.contrib import admin

from .models import (
    Asset,
    Assignment,
    AuditLog,
    Category,
    Company,
    CustomField,
    Department,
    Location,
    MaintenanceTicket,
    SavedReport,
    UserProfile,
    Vendor,
)


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "industry", "is_active")
    search_fields = ("name", "code", "industry")


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "company", "role")
    list_filter = ("company", "role")


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ("asset_tag", "name", "company", "category", "status", "location", "assigned_to")
    list_filter = ("company", "status", "category")
    search_fields = ("asset_tag", "name", "serial_number")


admin.site.register(Category)
admin.site.register(Location)
admin.site.register(Department)
admin.site.register(Vendor)
admin.site.register(CustomField)
admin.site.register(Assignment)
admin.site.register(MaintenanceTicket)
admin.site.register(AuditLog)
admin.site.register(SavedReport)
