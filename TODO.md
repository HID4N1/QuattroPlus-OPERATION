# TODO for Backend Stock and Quota Fixes

## Tasks
- [x] Update Winner model: In assign_gift, decrement stock, set gift_claimed=True, set claimed_at, create GiftStockHistory.
- [x] Update WinnerViewSet.claim_gift: Remove stock decrement, history creation, and gift_claimed setting since it's done on creation.
- [x] Update GameViewSet.draw_numbers: Add quota check before creating winners to prevent exceeding daily quota.
- [x] Test the changes to ensure stock is decremented on winner creation and quota is enforced.

## Followup Steps
- [x] Run tests to verify backend logic.
- [x] Update frontend to call backend for game play instead of local simulation.
