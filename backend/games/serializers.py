from rest_framework import serializers
from .models import Game, Ticket, Winner, Gift

class GameSerializer(serializers.ModelSerializer):
    class Meta:
        model = Game
        fields = '__all__'

class TicketSerializer(serializers.ModelSerializer):
    pos_name = serializers.CharField(source='pos.name', read_only=True)
    agent_name = serializers.CharField(source='agent.username', read_only=True)

    class Meta:
        model = Ticket
        fields = '__all__'
        read_only_fields = ('agent', 'game', 'winning_numbers', 'pos')

class GiftSerializer(serializers.ModelSerializer):
    class Meta:
        model = Gift
        fields = '__all__'

class WinnerSerializer(serializers.ModelSerializer):
    ticket_details = serializers.SerializerMethodField()
    agent_name = serializers.SerializerMethodField()
    gift_details = serializers.SerializerMethodField()

    class Meta:
        model = Winner
        fields = '__all__'

    def get_ticket_details(self, obj):
        return {
            'external_ticket_number': obj.ticket.external_ticket_number,
            'numbers': obj.ticket.numbers,
            'stake': obj.ticket.stake,
            'game_date': obj.ticket.game.game_date
        }

    def get_agent_name(self, obj):
        return obj.ticket.agent.username

    def get_gift_details(self, obj):
        if obj.gift:
            return {
                'name': obj.gift.name,
                'range': obj.gift.range,
                'stock_quantity': obj.gift.stock_quantity
            }
        return None
