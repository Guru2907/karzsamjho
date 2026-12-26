# P13 · The bot's picture and profile are live
- When: 27 Dec 2026, 04:11 AM IST · Who: agent for Gurpreet
- Did: a picture for the bot (a rupee with sound waves, orange and cream, readable at chat-list size) instead of the plain app icon. Gurpreet approved the words; `scripts/set_bot_profile.py --apply` was run once on @karzsamjho_demo_bot.
- Files: docs/media/bot-picture.png (new), scripts/set_bot_profile.py, CHANGELOG.md
- Proof: read back from Telegram after setting: the about line, the 342-character description, 1 picture.
- Status in docs/TASKS.md: review (P13)
- Next: tap the website's Telegram button on a real phone.
- Broken / risks: none for the app. Telegram's public web page for the bot can show the old text for a while.
