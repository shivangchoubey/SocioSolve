from django.contrib import admin
from .models import Project, Team, TeamMembership, Milestone, ProgressUpdate


class MilestoneInline(admin.TabularInline):
    model = Milestone
    extra = 1


class ProgressUpdateInline(admin.StackedInline):
    model = ProgressUpdate
    extra = 0
    readonly_fields = ('created_at',)


class TeamMembershipInline(admin.TabularInline):
    model = TeamMembership
    extra = 1


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'challenge', 'university', 'faculty_mentor', 'status', 'progress_percentage', 'start_date')
    list_filter = ('status', 'university', 'start_date')
    search_fields = ('title', 'challenge__title', 'university__name', 'faculty_mentor__full_name')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [MilestoneInline, ProgressUpdateInline]


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ('name', 'project', 'leader', 'created_at')
    search_fields = ('name', 'project__title', 'leader__full_name')
    inlines = [TeamMembershipInline]


@admin.register(TeamMembership)
class TeamMembershipAdmin(admin.ModelAdmin):
    list_display = ('user', 'team', 'role_in_team', 'is_leader', 'status', 'joined_at')
    list_filter = ('status', 'is_leader', 'joined_at')
    search_fields = ('user__full_name', 'user__email', 'team__name')


@admin.register(Milestone)
class MilestoneAdmin(admin.ModelAdmin):
    list_display = ('title', 'project', 'stage_order', 'is_completed', 'target_date', 'completed_at')
    list_filter = ('is_completed', 'stage_order')
    search_fields = ('title', 'project__title')


@admin.register(ProgressUpdate)
class ProgressUpdateAdmin(admin.ModelAdmin):
    list_display = ('title', 'project', 'author', 'progress_percentage', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('title', 'project__title', 'author__full_name')
