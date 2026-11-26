from django.contrib import admin
from .models import IndustryProfile, PartnershipRequest, Sponsorship


class SponsorshipInline(admin.TabularInline):
    model = Sponsorship
    extra = 0


@admin.register(IndustryProfile)
class IndustryProfileAdmin(admin.ModelAdmin):
    list_display = ('company_name', 'industry_sector', 'location', 'contact_email', 'verification_status', 'created_at')
    list_filter = ('verification_status', 'industry_sector', 'created_at')
    search_fields = ('company_name', 'location', 'contact_email', 'industry_sector')
    prepopulated_fields = {'slug': ('company_name',)}


@admin.register(PartnershipRequest)
class PartnershipRequestAdmin(admin.ModelAdmin):
    list_display = ('industry', 'partnership_type', 'challenge', 'project', 'status', 'created_at')
    list_filter = ('status', 'partnership_type', 'created_at')
    search_fields = ('industry__company_name', 'challenge__title', 'project__title')
    inlines = [SponsorshipInline]


@admin.register(Sponsorship)
class SponsorshipAdmin(admin.ModelAdmin):
    list_display = ('title', 'industry', 'project', 'amount_committed', 'currency', 'status', 'created_at')
    list_filter = ('status', 'currency', 'created_at')
    search_fields = ('title', 'industry__company_name', 'project__title')
