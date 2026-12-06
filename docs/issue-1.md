# Issue #1: Freed or bought stock is not given to meals that are still short

**Found by:** Robot Framework run on commit 1e4c1e9 (8 tests, 7 passed, 1 failed)
**Criterion:** AC-02 (and R-01 / AC-01 shopping list)
**Status:** fixed in the follow-up commit, regression test `Issue 1 ...` added

## Steps
1. Stock 500 g pasta. Plan `pasta_bake` (400 g) and `pasta_pesto` (400 g).
   Meal 1 reserves 400 g, meal 2 reserves 100 g, 300 g on the shopping list.
2. Cancel meal 1.

## Expected
Meal 2 now has its full 400 g reserved.

## Observed
`reserved pasta: expected 400, got 100`. The shopping list was correct (0 g),
but 400 g were free and meal 2 still had only 100 g reserved. The same happened after
`add pasta 300`: a meal planned later took the 300 g bought for meal 2.

## Fix
After a cancel or a purchase, free stock is given to meals that are still short,
the meal planned first gets served first.
