# Changelog

Work after the hackathon goes under [Unreleased]. The hackathon build is the tag `colossus-submission`.

## [Unreleased]

## [v2.0.0] - 2026-12-27
Everything built after the hackathon (tag `colossus-submission`).

### Docs (v2.0.0)
- README rewritten: about, one-tap demo, usage limits in plain words, what to know before trusting it, and what each person built.

### Added (D64: try the Telegram bot from the website)
- A "Try it on Telegram" button on the website (home page top and bottom, /how, /partners). On a phone it opens the bot; on a laptop it shows a QR and a link, because Telegram also works on computers. Before this the website talked about the bot but never linked to it.
- A one-tap demo in the bot (`/start demo`, what the button opens): two English lines, a sample loan ad, the real card and Hindi voice, then what they mean in English. The normal `/start` is unchanged. After the first time the sample is answered from the cache, so demos use no AI quota.
- The bot has its own picture (`docs/media/bot-picture.png`: a rupee with sound waves), an about line and a description, set on the live bot on 27 Dec 2026.
- The browser tab icon is the same rupee with sound waves (`web/public/favicon.png`); before, it was the starter template's purple lightning bolt.
- The installed phone app has the same icon too (Android and iPhone), so the bot, the website and the app all match. Android also gets a "maskable" version, so the icon fills the phone's icon shape.
- `scripts/set_bot_profile.py`: shows, and with `--apply` sets, the bot's about line, description and picture. `scripts/make_bot_qr.py` makes the QR.

### Changed (D63: the helper app is for the phone only)
- On a laptop or desktop, `/app`, `/check` and `/cases` now show one screen, "The helper app works on your phone", with the QR to scan. The app itself is not drawn there. Phones and tablets get the app as before. Making a laptop window narrow changes nothing: the rule is finger or mouse, not width.

### Added (D62: usage limits without a login)
- One person gets 10 new photo or voice checks a day and 3 a minute, and 30 SMS checks a day. "One person" is one Telegram chat, or one network address for the helper app. A repeated photo is free and never counts.
- All helper-app users together get at most 40 new photo or voice checks a day, so Telegram, the borrower's main door, always keeps its share of the free AI quota.
- A case code: after 10 wrong codes in an hour from one person, the door waits until the next hour, so a code cannot be found by trying them all (closes P7).
- New cases: 10 a day per person. Entries on one case: 50 a day.
- Over a limit the person sees a plain Hindi line ("Aaj ki limit poori ho gayi. Kal dobara bhejo."), in Telegram and in the app, never an error code.
- The limits are settings (`LIMIT_*` in `.env`). The counts are kept in the database, so a server restart does not reset them. Network addresses are stored only scrambled.

### Security (D61)
- No login is added. Instead the doors only the Telegram bot needs are locked: the bot's memory per chat (`/api/telegram/...`) and the route that stores a borrower's masked number now need the bot's own key; anyone else gets 403.
- Removed `GET /api/checks` (the list of every check). Nothing used it, and it showed every check to anyone. One check can still be opened by its id.
- A check that is too big is refused before any AI is called: photo over 12 MB, voice note over 2 MB, text over 2,000 characters. The person sees the usual Hindi "send again" line.
- `/api/health?fresh=true` re-checks the engines at most once in 10 seconds, however often it is called.

### Docs
- Docs brought up to date after D60: ARCHITECTURE (hosting, the three doors, case codes, photos, PDF parts, closing, all tables, privacy), README (who uses what, 667 tests), CLAUDE.md (post-hackathon rules, lender match as coded: whole name, 92 / 80), AGENTS, RUNBOOK (bot on Render), TESTING (Postgres run), START_HERE, PROGRESS status, TASKS (post-hackathon section). PLAN and PREP are marked as history.

### Added (D60)
- Log a threat: a type of threat (death or physical harm, verbal abuse, legal or police, shaming, visit, other) and up to 3 photos. A type can add a rule (e.g. legal adds H5). Photos are cleaned of hidden location data and protected by the record's hash chain.
- Close a case: pick a reason, type CASE CLOSED to confirm. A closed case keeps its record, PDF and verify, takes no new threats, and shows under "Closed" on the Cases page. A threat forwarded to the bot after closing opens a new case.

### Changed (D60)
- The evidence PDF is in three parts: evidence from page 1, the complaint always from a new page, the photos from a new page. It shows the case status (open or closed).

### Fixed
- The complaint letter no longer doubles a full stop after a lender name ending in "." ("Ltd..").

### Changed (bot and app split, D59)
- Every harassment case gets an 8-digit code that never changes. In Telegram, /helper gives it; in the app, Cases -> type the code opens the case. The app no longer lists everyone's cases (only "Cases on this phone"), case ids are random, and the "list every case" API route is gone.
- The bot no longer sends the evidence PDF and /pdf is removed: the helper gets the PDF in the app. After a saved threat the bot says which rules broke and points to /helper.
- The bot asks once for the borrower's number (Telegram's share button) and keeps only the last 4 digits (XXXXXX 1234); the case and the PDF show it with the borrower's Telegram name and where the case came from. A helper can add a phone the same way when starting a case in the app.
- The bot remembers the chosen voice language and the chat's case in the database, so a restart forgets nothing.
- "Share with helper" is removed from the check result.

### Changed (database, D58)
- Hosted data now lives in Postgres on Neon instead of a SQLite file on Render's disk, so checks and harassment cases survive Render restarts and redeploys. Local work and tests still use SQLite.
- After a restart, a repeated photo is still answered from the database with no AI call, and a missing Hindi MP3 is made again on first play.

### Changed
- Website: no button opens the helper app on a laptop any more; "Get the app" buttons open a picture QR (the code itself forms a vegetable vendor's face) to scan with the phone. Phones get one "Open the app" button instead of the QR (D57).
- `/join` follows the light/dark theme like the other pages (its opening was always black).
- Helper app: new Home at `/app` (what it does, Check, Cases, the Telegram bot, how a check works); the install button moved there from `/check`; the installed app starts on Home.
- Light and dark: the saved theme is applied before the first paint (no light flash), and the phone status bar follows the theme.

### Fixed
- `/how` was wider than a phone screen (sideways scrolling); now fits at 360 px.
- `/how` limit "voice notes are understood in Hindi only" removed: Bengali and Marathi voice notes work.

## [colossus-submission] - 2026-11-14
COLOSSUS 3.0 submission (13-14 Nov 2026, FinTech track, Team Y2K Devs), built in about 21 hours. Commit `c5b4b0a`, the state of the code at judging (14 Nov 2026, 9:00 AM IST). Release: https://github.com/Guru2907/karzsamjho/releases/tag/colossus-submission

### Built
- Telegram bot: photo, pasted SMS or Hindi voice note -> rupee card (in hand, repay, days, extra) + Hindi voice; "pay first" scam warning.
- AI copies the printed numbers, Python does all the maths; a second model re-reads when numbers disagree; unclear numbers show "couldn't verify"; impossible readings (repay more than 10 times the loan) too.
- Lender check against RBI's published lists (digital lending apps, registered NBFCs, cancelled registrations) with the list date, and one next step per check.
- Harassment log: forwarded threats -> RBI recovery-agent rules H1-H5 -> hash-chained record -> English evidence PDF with masking and a tamper check.
- Backups: a second AI model when the first fails; the card still arrives without voice.
- Helper web app (check, cases, log threats and calls, PDF, verify; installable) and a public website.
- Hosted: web on Vercel, API on Render. 625 automated tests.

### Measured at submission
- Demo pack of 15 synthetic offers: 15 of 15 as expected, no wrong number shown as verified, median 2.3 s per check. Harassment samples: 5 of 5.

### Partial or missing
- Bengali and Marathi voices and listening: drafts, not approved by a native speaker.
- Rule H6 (5 or more calls a day) is in code, but calls cannot be logged from Telegram.
- Not built: WhatsApp, a consent step for keeping evidence, real-user testing. All test data is synthetic.
