from django.db import models
from cores.models import BaseModel
from games.models import Winner, Gift

class GiftClaim(BaseModel):
    """
    Model to track gift claims for analytics.
    """
    winner = models.OneToOneField(Winner, on_delete=models.CASCADE, related_name='claim_record')
    claimed_at = models.DateTimeField()
    gift_name = models.CharField(max_length=100)
    gift_range = models.CharField(max_length=1, choices=[('A', 'A'), ('B', 'B'), ('C', 'C')])

    def __str__(self):
        return f"Claim: {self.winner} - {self.gift_name}"

class GiftStockHistory(BaseModel):
    """
    Model to track changes in gift stock for analytics.
    """
    gift = models.ForeignKey(Gift, on_delete=models.CASCADE, related_name='stock_history')
    change_amount = models.IntegerField()  # Positive for additions, negative for reductions
    reason = models.CharField(max_length=100)  # e.g., 'initial_stock', 'claim', 'restock'
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Stock change: {self.gift.name} - {self.change_amount} ({self.reason})"
