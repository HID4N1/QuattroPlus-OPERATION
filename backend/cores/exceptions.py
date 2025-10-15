class InsufficientQuotaError(Exception):
    """Raised when daily gift quota is exhausted."""
    pass

class InvalidTicketError(Exception):
    """Raised when external ticket validation fails."""
    pass

class GameRuleViolationError(Exception):
    """Raised when game rules are broken."""
    pass

class AgentLimitExceededError(Exception):
    """Raised when agent exceeds daily ticket limit."""
    pass
