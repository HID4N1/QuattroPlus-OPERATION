from datetime import date

GIFT_RANGES = {
    'A': {'min': 50, 'max': float('inf')},  # 50+
    'B': {'min': 10, 'max': 50},           # 10-50
    'C': {'min': 5, 'max': 10},            # 5-10
}

# Gift stock percentages by range
RANGE_PERCENTAGES = {
    'A': 0.10,  # 10%
    'B': 0.30,  # 30%
    'C': 0.60,  # 60%
}

# Game rules
GAME_RULES = {
    'min_matches': 2,
    'number_pool': list(range(1, 10)),  # 1-9
    'draw_count': 4,
}

# Agent limits
AGENT_LIMITS = {
    'daily_ticket_capacity': 1500,
}

# Campaign constants
TOTAL_CAMPAIGN_WINNERS = 5000

# Keep for backward compatibility
INITIAL_QUOTA_TARGETS = {
    1: 709, 2: 652, 3: 600, 4: 552, 5: 508, 6: 467, 7: 429, 8: 394, 9: 362, 10: 333,
    11: 306, 12: 282, 13: 259, 14: 238
}





