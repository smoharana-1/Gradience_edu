from django.contrib import admin

from .models import CounsellorProfile


@admin.register(CounsellorProfile)
class CounsellorProfileAdmin(admin.ModelAdmin):
    list_display = ("employee_code", "user", "specialization", "max_active_leads", "is_available")
    search_fields = ("employee_code", "user__email", "user__full_name", "specialization")
