from django.contrib import admin
from .models import Quota

@admin.register(Quota)
class QuotaAdmin(admin.ModelAdmin):
    list_display = ('day', 'target_winners', 'actual_winners', 'status', 'is_adjusted', 'carry_forward_available')
    list_filter = ('status', 'is_adjusted')
    search_fields = ('day',)
    ordering = ('day',)
    readonly_fields = ('created_at', 'updated_at')

    actions = ['force_close', 'reset_adjustment']

    def force_close(self, request, queryset):
        queryset.update(status='closed')
    force_close.short_description = "Force close selected quotas"

    def reset_adjustment(self, request, queryset):
        from cores.constants import INITIAL_QUOTA_TARGETS
        for quota in queryset:
            quota.is_adjusted = False
            quota.target_winners = INITIAL_QUOTA_TARGETS.get(quota.day, 0)
            quota.save()
    reset_adjustment.short_description = "Reset adjustments for selected quotas"
