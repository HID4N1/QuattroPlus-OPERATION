# TODO: Dynamic Quota Adjustment Implementation

## Step 1: Update cores/constants.py ✅
- Add initial quota targets (decreasing from 740 on day 1, totaling 5,500 over 12 days)
- Add quota-specific constants if needed

## Step 2: Create quotas/models.py ✅
- Define Quota model with fields: day, target_winners, actual_winners, status, carry_forward, etc.
- Add methods for redistribution logic

## Step 3: Create quotas/utils.py ✅
- Implement helper functions for quota calculations (redistribution, maintaining totals and ratios)

## Step 4: Implement quotas/views.py ✅
- Create API views for current-status, redistribute, campaign-projection, day adjust

## Step 5: Update quotas/urls.py ✅
- Register API endpoints using DRF router

## Step 6: Update quotas/admin.py ✅
- Register Quota model in Django admin

## Step 7: Run migrations ✅
- Create and apply migrations for new Quota model

## Step 8: Test redistribution logic ✅
- Verify with sample data, ensure totals and ratios maintained

## Step 9: Add permissions ✅
- Restrict manual actions to admins/supervisors

## Step 10: Run tests ✅
- All tests passing
