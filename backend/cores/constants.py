from datetime import date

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

# Campaign start date
CAMPAIGN_START_DATE = date(2025, 11, 24)  # Day 1 starts on 2025-11-24

# Dev campaign start date
DEV_CAMPAIGN_START_DATE = date.today()  # Dev starts today

# Initial quota targets (decreasing, summing to 5000)
INITIAL_QUOTA_TARGETS = {
    1: 709,     #Day 15/11
    2: 655,     #Day 16/11
    3: 600,     #Day 17/11
    4: 546,     #Day 18/11
    5: 492,     #Day 19/11
    6: 438,     #Day 20/11
    7: 384,     #Day 21/11
    8: 330,     #Day 22/11
    9: 276,     #Day 23/11
    10: 222,    #Day 24/11
    11: 168,    #Day 25/11
    12: 110,    #Day 26/11
    13: 60,     #Day 27/11
    14: 10,     #Day 28/11
}

# Dev quota constants (small, 4 days)
DEV_TOTAL_CAMPAIGN_WINNERS = 100
DEV_INITIAL_QUOTA_TARGETS = {
    1: 25,
    2: 25,
    3: 25,
    4: 25,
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

# POS traffic multipliers for best days (POS ID: {day: multiplier})
# Example: POS1 has 20% more traffic on day 1, 50% on day 7
POS_TRAFFIC_MULTIPLIERS = {
    #1: {1: 1.2, 7: 1.5},  # Assuming POS IDs start from 1
    # 2: {2: 1.3, 8: 1.4},
    # 3: {3: 1.1, 9: 1.2},
    # 4: {4: 1.25, 10: 1.35},
    # 5: {5: 1.15, 11: 1.25},
    # 6: {6: 1.2, 12: 1.3},
    # 7: {7: 1.4, 13: 1.5},
    # 8: {8: 1.3, 14: 1.4},
    # 9: {9: 1.2},
    # 10: {10: 1.25},
    # 11: {11: 1.3},
    # 12: {12: 1.35},
}


