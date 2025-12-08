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
    list_display = ('day', 'target', 'target_a', 'target_b', 'target_c', 'actual', 'actual_a', 'actual_b', 'actual_c', 'status', 'carry_forward_available')
    list_filter = ('status',)
    search_fields = ('day',)
    ordering = ('day',)
    readonly_fields = ('created_at', 'updated_at')

    actions = ['force_close']

    def force_close(self, request, queryset):
        queryset.update(status='closed')
    force_close.short_description = "Force close selected quotas"
