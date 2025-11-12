GIFT_RANGES = {
    'A': {'min': 50, 'max': float('inf')},  # 50+
    'B': {'min': 10, 'max': 50},           # 10-50
    'C': {'min': 5, 'max': 10},            # 5-10
}



CAMPAIGN_DAYS = 14

# Total campaign winners
TOTAL_CAMPAIGN_WINNERS = 5000

# Gift stock percentages by range
RANGE_PERCENTAGES = {
    'A': 0.10,  # 10%
    'B': 0.30,  # 30%
    'C': 0.60,  # 60%
}
TOTAL_RANGE_WINNERS = {
    'A': int(TOTAL_CAMPAIGN_WINNERS * RANGE_PERCENTAGES['A']),
    'B': int(TOTAL_CAMPAIGN_WINNERS * RANGE_PERCENTAGES['B']),
    'C': int(TOTAL_CAMPAIGN_WINNERS * RANGE_PERCENTAGES['C']),
}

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
    13: 230,
    14: 195,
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


