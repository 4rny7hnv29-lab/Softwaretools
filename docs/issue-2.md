# Issue #2: Negative stock and recipe amounts of 0 are accepted

**Found by:** Lecture 4 boundary-value / equivalence-class tests (`tests/boundary_values.robot`),
run on the commit that added them: 34 tests, 32 passed, 2 failed (T5, T6).
**Criterion:** R-01 (stock never below 0), AC-01
**Status:** fixed in the follow-up commit, T5 and T6 pass

## T5: X = -1 g pasta in stock, Y = 300 g per meal
- **Expected:** the planner rejects the data ("stock cannot be negative").
- **Observed:** accepted. The inventory shows stock -1 g and free -1 g, the shopping
  list shows 601 g. This breaks R-01 ("stock never below 0"). A typo in `stock.csv`
  would go unnoticed.

## T6: X = 500 g, Y = 0 g pasta per meal
- **Expected:** the recipe is rejected ("amount must be > 0").
- **Observed:** accepted. A meal is planned that reserves nothing. Recipes added in the
  app were already checked, but recipes from `recipes.json` were not.

## Fix
`Planner` now checks the data when it is created or loaded: every stock amount must be
0 or more, every recipe amount must be more than 0. Otherwise it raises an error.
