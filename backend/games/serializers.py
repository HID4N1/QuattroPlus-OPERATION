from rest_framework import serializers
from .models import Game, Ticket, Winner, Gift
from cores.constants import GAME_RULES, GIFT_RANGES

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

    def validate_numbers(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Numbers must be a list.")
        if len(value) != GAME_RULES['draw_count']:
            raise serializers.ValidationError(f"Exactly {GAME_RULES['draw_count']} numbers are required.")
        if not all(isinstance(num, int) for num in value):
            raise serializers.ValidationError("All numbers must be integers.")
        # Check if all numbers are in the allowed pool
        invalid_numbers = [num for num in value if num not in GAME_RULES['number_pool']]
        if invalid_numbers:
            raise serializers.ValidationError(f"All numbers must be in the allowed pool {GAME_RULES['number_pool']}. Invalid numbers: {invalid_numbers}.")
        return value

    def validate_stake(self, value):
        if value <= 0:
            raise serializers.ValidationError("Stake must be a positive number.")
        # Validate stake is in GIFT_RANGES - allow any stake >= min of any range
        min_stakes = [range_dict['min'] for range_dict in GIFT_RANGES.values()]
        if value < min(min_stakes):
            raise serializers.ValidationError(f"Stake must be at least {min(min_stakes)}. Provided stake: {value}.")
        return value

    def validate_external_ticket_number(self, value):
        if not value or not isinstance(value, str):
            raise serializers.ValidationError("External ticket number is required and must be a string.")
        value = value.strip()
        if not value:
            raise serializers.ValidationError("External ticket number cannot be empty after trimming whitespace.")
        return value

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
