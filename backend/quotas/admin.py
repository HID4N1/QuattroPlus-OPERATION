from django.contrib import admin
from .models import Quota, DailyActivePOS

@admin.register(DailyActivePOS)
class DailyActivePOSAdmin(admin.ModelAdmin):
    list_display = ('day', 'pos')
    list_filter = ('day', 'pos')
    search_fields = ('day', 'pos__name')
    ordering = ('day', 'pos')

@admin.register(Quota)
class QuotaAdmin(admin.ModelAdmin):
    list_display = ('day', 'pos', 'target_winners', 'target_a', 'target_b', 'target_c', 'actual_winners', 'status', 'is_adjusted', 'carry_forward_available')
    list_filter = ('status', 'is_adjusted', 'pos')
    search_fields = ('day', 'pos__name')
    ordering = ('pos', 'day')
    readonly_fields = ('created_at', 'updated_at')

    actions = ['force_close', 'reset_adjustment']

    def force_close(self, request, queryset):
        queryset.update(status='closed')
    force_close.short_description = "Force close selected quotas"

    def reset_adjustment(self, request, queryset):
        from cores.constants import INITIAL_QUOTA_TARGETS, POS_TRAFFIC_MULTIPLIERS, RANGE_PERCENTAGES
        for quota in queryset:
            quota.is_adjusted = False
            base_target = INITIAL_QUOTA_TARGETS.get(quota.day, 0)
            multiplier = 1.0
            if quota.pos and quota.pos.id in POS_TRAFFIC_MULTIPLIERS and quota.day in POS_TRAFFIC_MULTIPLIERS[quota.pos.id]:
                multiplier = POS_TRAFFIC_MULTIPLIERS[quota.pos.id][quota.day]
            quota.target_winners = int(base_target * multiplier)
            quota.target_a = int(quota.target_winners * RANGE_PERCENTAGES['A'])
            quota.target_b = int(quota.target_winners * RANGE_PERCENTAGES['B'])
            quota.target_c = quota.target_winners - quota.target_a - quota.target_b
            quota.save()
    reset_adjustment.short_description = "Reset adjustments for selected quotas"
