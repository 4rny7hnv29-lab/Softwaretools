# Release notes

## v1.0 · final demo version, 16 December 2026
- **Version:** the commit on `main` tagged `v1.0` (contains this entry).
- **New:** TC-13 and TC-14 are now automated (`tests/concurrency_timing.robot`), see `docs/tc13-tc14.md`.
  - TC-13: 3 flatmates send 15 plan requests at the same moment. No request is lost, only the
    500 g pasta in stock is reserved, R-01 holds. Repeated 10 times per run.
  - TC-14: 120 timed API calls; slowest about 12 ms locally, limit 2 s.
- **Evidence:** Robot Framework 39/39 locally and in GitHub Actions. Check that the tests can fail:
  with the server lock removed, both TC-13 tests go red (TC-14 stays green).
- **Fixed F-6:** with many requests at the same moment the server dropped connections (TC-13 red about
  1 in 10 runs). `app.py` now keeps a longer connection queue. Data, rules and UI are unchanged, so the
  reproduction steps stay the same.
- **Known limitations:** synthetic data only; test PINs are not real security; logins are kept in
  memory; TC-14 measures the API, not the time the browser needs to draw the page.

## v1.0-rc1 · demo candidate for 16 December 2026
- **Candidate:** the commit on `main` that contains this file (after PR #2).
- **New:** F-5 fixed. "Reset demo" is blocked while other people have planned meals (AC-04).
- **Evidence:** Robot Framework 36/36 in GitHub Actions on every commit of PR #1 after the fix and on `main`.
- **Run steps:** see README and `docs/reproduce.md`.
- **Decision:** ready for the demo once a teammate has reproduced `docs/reproduce.md` (steps 3, 5, 6, 7) on their own laptop.

## Fallback · `291225a`
- Last revision that passed all core checks (34/34) before F-5.
- **Known limitation:** "Reset demo" deletes all meals, also those of other flatmates. In the
  demo, only press Reset when you are logged in and all meals are yours.
- Uses the same data files, so switching back needs no data migration.

## Known limitations of the candidate
- Synthetic data only; test PINs are not real security; logins are kept in memory.
- Not verified at rc1: several flatmates at the same time (TC-13), UI response time (TC-14). Both verified in v1.0.
