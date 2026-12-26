# P13 · The phone app's icon matches the bot and the website
- When: 27 Dec 2026, 04:16 AM IST · Who: agent for Gurpreet
- Did: the installed app's icons (Android 192 and 512, iPhone 180) are the rupee with sound waves, like the bot's picture and the browser tab. The manifest also offers them as "maskable". New file names, so phones are more likely to notice the change.
- Files: web/public/icons/rupee-voice-192.png, rupee-voice-512.png (new), web/public/apple-touch-icon.png, web/public/manifest.json, CHANGELOG.md; removed the old web/public/icons/icon-180, icon-192, icon-512 and apple-touch-icon (nothing uses them now)
- Proof: `npm run build` passes and the build holds the new files; the drawing stays inside Android's safe zone (0.396 of the width, limit 0.400); previewed as a circle, rounded square and square.
- Status in docs/TASKS.md: review (P13)
- Next: none
- Broken / risks: NOT tried on a real phone. An app that is already installed keeps its old icon: Android may update it by itself later, an iPhone needs the app removed and added again.
