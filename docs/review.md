# Review comment (linked to AC-02)

**Reviewer:** Max (tests) · **Driver:** João (build) · **Commit:** 1e4c1e9

> AC-02 says the reservation is released *and the list updates*. The shopping list
> updates correctly, but the released 400 g pasta stays free instead of going to
> meal 2, which still needs 300 g. `cancel_meal()` only deletes the meal and never
> looks at meals that are still short. Evidence: Robot test
> "AC-02 Cancelling a meal releases the reservation and updates the list" fails with
> `reserved pasta: expected 400, got 100`. Please re-allocate free stock to waiting
> meals after cancel (and after add) and keep this test as a regression test.

**Outcome:** accepted, fixed in the follow-up commit; Robot run 9 of 9 passed.
**Still unverified:** concurrent use by several flatmates (the prototype is a single-user CLI).
