# Finding F-5: "Reset demo" deletes other people's meals

**Session:** Lecture 5 (Delivery, maintainability and evolution)
**Criterion:** AC-04 (only the person who planned a meal can cancel or cook it)
**Found by:** impact review of the authorisation area (Lecture 5, slide 5): which other
action can change a meal that is not yours?

## Original version and behaviour
- Revision `291225a` (main before the change), 34/34 Robot tests green.
- Max plans "Pasta bake". João logs in and presses **Reset demo**.
- Server answers HTTP 200, Max's meal is gone, 400 g pasta are free again.
- No test covered this, so the green suite did not show the gap.

## Change (one focused change)
- Test first, `fdc47d0`: new AC-04 test expects HTTP 403. It fails on the old code
  ("expected HTTP 403, got 200"), Actions run 47842531870.
- Fix, `62ad15b`: `/api/reset` answers HTTP 403 with the owners' names while any planned
  meal belongs to someone else. The UI shows the message.
- Delivered through pull request #1, merged as `0565f2f` after the check was green.

## Verification after the change
- Criterion: "AC-04 Reset demo cannot delete someone else's meals" passes.
- Related regression check: "reset still works when all meals are your own" passes;
  owner cancel, 403 for cook/cancel by others and 401 without login still pass.
- Full suite: 36/36 on `62ad15b` and on the merge commit `0565f2f`.
