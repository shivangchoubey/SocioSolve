from django.contrib import admin
from .models import Category, Challenge, ChallengeAttachment, ChallengeAdoptionRequest


class ChallengeAttachmentInline(admin.TabularInline):
    model = ChallengeAttachment
    extra = 1


class ChallengeAdoptionRequestInline(admin.TabularInline):
    model = ChallengeAdoptionRequest
    extra = 0
    readonly_fields = ('submitted_by', 'university', 'created_at')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'created_at')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)


@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'submitter', 'location', 'priority', 'status', 'is_featured', 'created_at')
    list_editable = ('is_featured',)
    list_filter = ('status', 'priority', 'category', 'is_featured', 'created_at')
    search_fields = ('title', 'description', 'location', 'submitter__email', 'submitter__full_name')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [ChallengeAttachmentInline, ChallengeAdoptionRequestInline]
    date_hierarchy = 'created_at'


@admin.register(ChallengeAttachment)
class ChallengeAttachmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'challenge', 'file_type', 'uploaded_at')
    search_fields = ('title', 'challenge__title')


@admin.register(ChallengeAdoptionRequest)
class ChallengeAdoptionRequestAdmin(admin.ModelAdmin):
    list_display = ('challenge', 'university', 'submitted_by', 'estimated_duration_months', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('challenge__title', 'university__name', 'submitted_by__email')
