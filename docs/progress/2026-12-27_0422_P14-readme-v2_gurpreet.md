# P14 · README rewrite and v2.0.0
- When: 27 Dec 2026, 04:22 AM IST · Who: agent for Gurpreet
- Did: rewrote the README for a first-time reader: about, one-tap demo, a table of every usage limit and when it ends, honest limits, and what each person built (from git history). CHANGELOG [Unreleased] became [v2.0.0]. The API reports version 2.0.0.
- Files: README.md, CHANGELOG.md, api/main.py (version only), docs/TASKS.md
- Proof: the limits in the README were compared with api/core/config.py; commit counts from `git shortlog -sn --no-merges`, PR counts from GitHub; every link and file path in the README was checked.
- Status in docs/TASKS.md: review
- Next: after the merge, publish the GitHub release v2.0.0 from main.
- Broken / risks: the old README said the whole suite also passes on Postgres; that was run at 667 tests (17 Nov), not since, so the sentence is gone. Usage limits (D62) still need that run.
