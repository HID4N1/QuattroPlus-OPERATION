from django.contrib import admin
from .models import Game, Ticket, Winner, Gift
from django.utils import timezone

@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ('game_date', 'status', 'drawn_numbers', 'created_at')
    list_filter = ('status', 'game_date')
    search_fields = ('game_date',)

@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('external_ticket_number', 'agent', 'game', 'stake', 'numbers', 'winning_numbers', 'pos', 'phone_number', 'age_verified', 'created_at', 'Is_quatro_plus', 'CRC', 'Detaillant')
    list_filter = ('game', 'stake', 'pos', 'age_verified', 'created_at', 'Is_quatro_plus')
    search_fields = ('external_ticket_number', 'agent__username', 'game__game_date', 'phone_number')

@admin.register(Gift)
class GiftAdmin(admin.ModelAdmin):
    list_display = ('name', 'range', 'stock_quantity', 'created_at', 'updated_at')
    list_filter = ('range',)
    search_fields = ('name',)

@admin.register(Winner)
class WinnerAdmin(admin.ModelAdmin):
    list_display = ('ticket', 'matches_count', 'gift', 'gift_claimed', 'claimed_at', 'pos_name', 'gift_range', 'created_at')
    list_filter = ('matches_count', 'gift__range', 'gift_claimed', 'claimed_at', 'ticket__pos__city', 'created_at')
    search_fields = ('ticket__agent__username', 'ticket__external_ticket_number', 'gift__name')
    ordering = ('-claimed_at',)
    readonly_fields = ('created_at', 'updated_at', 'ticket', 'gift', 'matches_count')

    fieldsets = (
        ('Winner Information', {
            'fields': ('ticket', 'matches_count')
        }),
        ('Gift Assignment', {
            'fields': ('gift', 'gift_claimed', 'claimed_at'),
            'description': 'Gift assignment and claiming status.'
        }),
    )

    def pos_name(self, obj):
        return obj.ticket.pos.name if obj.ticket.pos else "N/A"
    pos_name.short_description = "POS"
    pos_name.admin_order_field = 'ticket__pos__name'

    def gift_range(self, obj):
        return obj.gift.range if obj.gift else "N/A"
    gift_range.short_description = "Range"
    gift_range.admin_order_field = 'gift__range'

    actions = ['mark_as_claimed', 'bulk_assign_gifts']

    def mark_as_claimed(self, request, queryset):
        queryset.filter(gift__isnull=False).update(
            gift_claimed=True,
            claimed_at=timezone.now()
        )
    mark_as_claimed.short_description = "Mark selected winners as claimed"

    def bulk_assign_gifts(self, request, queryset):
        # Bulk assign gifts to winners who don't have gifts yet
        for winner in queryset.filter(gift__isnull=True):
            winner.assign_gift()
            winner.save()
    bulk_assign_gifts.short_description = "Bulk assign gifts to winners"
