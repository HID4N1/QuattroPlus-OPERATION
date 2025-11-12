from django.contrib import admin
from .models import Game, Ticket, Winner, Gift

@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ('game_date', 'status', 'drawn_numbers', 'created_at')
    list_filter = ('status', 'game_date')
    search_fields = ('game_date',)

@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ('external_ticket_number', 'agent', 'game', 'stake', 'numbers', 'winning_numbers', 'pos', 'phone_number', 'age_verified', 'created_at', 'Is_quatro_plus')
    list_filter = ('game', 'stake', 'pos', 'age_verified', 'created_at', 'Is_quatro_plus')
    search_fields = ('external_ticket_number', 'agent__username', 'game__game_date', 'phone_number')

@admin.register(Gift)
class GiftAdmin(admin.ModelAdmin):
    list_display = ('name', 'range', 'stock_quantity', 'created_at', 'updated_at')
    list_filter = ('range',)
    search_fields = ('name',)

@admin.register(Winner)
class WinnerAdmin(admin.ModelAdmin):
    list_display = ('ticket', 'matches_count', 'gift', 'gift_claimed', 'claimed_at', 'created_at')
    list_filter = ('matches_count', 'gift__range', 'gift_claimed', 'created_at')
    search_fields = ('ticket__agent__username', 'ticket__external_ticket_number')
    readonly_fields = ('gift',)
