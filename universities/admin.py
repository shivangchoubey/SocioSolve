from django.contrib import admin
from .models import UniversityProfile, Department, UniversityExpertise


class DepartmentInline(admin.TabularInline):
    model = Department
    extra = 1


class UniversityExpertiseInline(admin.TabularInline):
    model = UniversityExpertise
    extra = 1


@admin.register(UniversityProfile)
class UniversityProfileAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'location', 'contact_email', 'verification_status', 'created_at')
    list_filter = ('verification_status', 'created_at')
    search_fields = ('name', 'code', 'location', 'contact_email')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [DepartmentInline, UniversityExpertiseInline]


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'university', 'head_of_department', 'contact_email')
    list_filter = ('university',)
    search_fields = ('name', 'head_of_department', 'university__name')


@admin.register(UniversityExpertise)
class UniversityExpertiseAdmin(admin.ModelAdmin):
    list_display = ('area_name', 'university', 'department', 'created_at')
    list_filter = ('university',)
    search_fields = ('area_name', 'university__name')
