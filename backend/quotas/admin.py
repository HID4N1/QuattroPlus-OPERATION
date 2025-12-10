from django.contrib import admin
from .models import Quota, PosLimit
from django.utils import timezone


@admin.register(PosLimit)
class PosLimitAdmin(admin.ModelAdmin):
    list_display = ('day', 'pos', 'max_winners_a', 'max_winners_b', 'max_winners_c', 'is_active', 'current_usage')
    list_filter = ('is_active', 'day', 'pos__city')
    search_fields = ('pos__name', 'pos__address')
    ordering = ('-day', 'pos__name')
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('Basic Information', {
            'fields': ('day', 'pos', 'is_active')
        }),
        ('Winner Limits', {
            'fields': ('max_winners_a', 'max_winners_b', 'max_winners_c'),
            'description': 'Maximum winners allowed per gift range for this POS on this day.'
        }),
    )

    def current_usage(self, obj):
        """Show current winners vs limits for this POS on this day"""
        from .services.pos_limits import get_pos_current_winners
        current = get_pos_current_winners(obj.day, obj.pos_id)
        return f"A:{current['A']}/{obj.max_winners_a} B:{current['B']}/{obj.max_winners_b} C:{current['C']}/{obj.max_winners_c}"
    current_usage.short_description = "Current Usage (A/B/C)"

    actions = ['bulk_set_limits', 'deactivate_limits']

    def bulk_set_limits(self, request, queryset):
        # Bulk action to set limits for selected POS limits
        pass  # Implementation would require a form
    bulk_set_limits.short_description = "Bulk set winner limits"

    def deactivate_limits(self, request, queryset):
        queryset.update(is_active=False)
    deactivate_limits.short_description = "Deactivate selected POS limits"


@admin.register(Quota)
class QuotaAdmin(admin.ModelAdmin):
    list_display = ('day', 'target', 'target_a', 'target_b', 'target_c', 'actual', 'actual_a', 'actual_b', 'actual_c', 'status', 'carry_forward_available')
    list_filter = ('status',)
    search_fields = ('day',)
    ordering = ('day',)
    readonly_fields = ('created_at', 'updated_at')

    actions = ['force_close']

    def force_close(self, request, queryset):
        queryset.update(status='closed')
    force_close.short_description = "Force close selected quotas"
