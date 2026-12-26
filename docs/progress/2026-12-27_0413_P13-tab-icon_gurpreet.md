# P13 · The browser tab icon
- When: 27 Dec 2026, 04:13 AM IST · Who: agent for Gurpreet
- Did: the website's tab icon is now the rupee with sound waves (same as the bot's picture). The old one was the starter template's purple lightning bolt.
- Files: web/public/favicon.png (new), web/public/favicon.svg (removed, nothing else used it), web/index.html, CHANGELOG.md
- Proof: `npm run build` passes and the built page points to /favicon.png; previewed at 96, 32 and 16 px on light and dark.
- Status in docs/TASKS.md: review (P13)
- Next: none
- Broken / risks: a browser can keep the old icon for a while; a hard refresh (Ctrl + Shift + R) usually fixes it. The installed app's icon is not changed.
