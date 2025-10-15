# Gift stake thresholds
GIFT_RANGES = {
    'A': {'min': 50, 'max': float('inf')},  # 50+
    'B': {'min': 12, 'max': 50},           # 12-50
    'C': {'min': 7.5, 'max': 12},          # 7.5-12
}

# Campaign schedule (12 days)
CAMPAIGN_DAYS = 12

# Total campaign winners
TOTAL_CAMPAIGN_WINNERS = 5500

# Initial quota targets (decreasing, summing to 5500)
INITIAL_QUOTA_TARGETS = {
    1: 652,
    2: 617,
    3: 582,
    4: 546,
    5: 511,
    6: 476,
    7: 441,
    8: 405,
    9: 370,
    10: 335,
    11: 300,
    12: 265,
}

# Game rules
GAME_RULES = {
    'min_matches': 1,
    'number_pool': list(range(1, 11)),  # 1-10
    'draw_count': 4,  # 4 numbers drawn
}

# Agent limits
AGENT_LIMITS = {
    'daily_ticket_capacity': 1000,  # Example value; adjust as needed
}


