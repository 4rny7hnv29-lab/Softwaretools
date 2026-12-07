# Release notes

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
- Not verified: several flatmates at the same time (TC-13), UI response time (TC-14).
