# P12 · The helper app is for the phone only
- When: 27 Dec 2026, 5:00 AM IST · Who: agent for Gurpreet
- Did: D63. On a laptop or desktop, /app, /check, /cases and /cases/:id show one screen ("The helper app works on your phone" + the QR) and the app's pages are not drawn. Phones and tablets get the app as before. The rule is finger or mouse (`pointer: coarse`), not window width, the same rule as the website's "Get the app" button.
- Files: web/src/App.tsx, web/src/components/PhoneOnly.tsx (new), web/src/lib/useIsPhone.ts (new), CLAUDE.md, CHANGELOG.md, README.md, docs/DECISIONS.md, docs/TASKS.md, docs/DEMO.md, docs/RUNBOOK.md, docs/ARCHITECTURE.md
- Proof: `npm run build` passes, `oxlint` has no new warning, `pytest -q` -> 700 passed (no backend change). Headless Chrome screenshots on the local dev server: as a laptop, /app, /check (also with a 420 px wide window) and /cases/<id> show the QR screen; as a phone (coarse pointer), /app and /check show the app; the website's home page is unchanged.
- Status in docs/TASKS.md: review
- Next: nothing planned in this area.
- Broken / risks: NOT tried on a real phone or tablet, only in Chrome's phone mode: after the deploy open the app once on an Android phone and an iPhone. A laptop demo of the app now needs Chrome's phone view (docs/DEMO.md, luck-proofing 2). It is not a lock: Chrome's phone view or a direct call to the server gets past it; the server's limits (D62) still count that caller.
