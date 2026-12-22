from django.contrib import admin

from .models import StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "state", "city", "highest_qualification", "preferred_course", "assigned_counsellor")
    search_fields = ("user__email", "user__full_name", "state", "city", "preferred_course")
