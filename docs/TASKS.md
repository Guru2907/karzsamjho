# TASKS.md: KarzSamjho task list

How to use: pick one task by ID ("Do task B3"). Status is one of: todo, doing (name), review, done. Change the Status line when you start, when it is ready for checking, and when someone else has checked it. Read CLAUDE.md first. Touch only the files listed. A task is finished only when its "Done when" is true on the main branch and someone who did not build it has checked it. Progress entries: one new file per task in docs/progress/ (D43).

Type: M = must build. S = stretch, only after the 7:30 PM gate on 13 Nov has passed. Nothing new after the 5:00 AM freeze on 14 Nov (moved from 3:30 AM, D46).

## Right now: handover at 1:20 AM (D45): Siddeshwar owns all backend + bot (C2, F6, D9, D10, B12, D8, C3, B13, D11); Gurpreet the landing page (H1-H3); Tejaswini the web app (E); Anam the data (G). See docs/PLAN.md "Handover".

## Earlier: the night plan (from 9:00 PM, D38). Owners, order and prompts: docs/PLAN.md "Night plan"

Wave 1 (D40) is DONE and merged (12:50 AM). It was, in order: Gurpreet: B9b, A3, F2, C1, A5, B11. Siddeshwar: F1, C4, F3, D5, then D9, D10, D8, D11. Tejaswini: E2/E3/E9, E6, E4/E5, E8, E7. Anam: G4, G2, G8, G3. Everything else is later; a later task joins wave 1 only if a wave-1 feature would stay incomplete without it.

## Earlier: the 7:30 PM review (re-plan at 4:50 PM, D25)

Owners, order, target times and signatures are in docs/PLAN.md. In scope tonight:
- Lead: A4 (without the cache), A6, A7, B1, B2, B6, B7, B8
- Claude Code teammate: B3, B4, B5, D2, D3, D4
- PWA teammate: E2, E3, E9, E6, E7
- Data teammate: G3, G8, then G1, G2, G4; also I1 (mentor questions) and I3 (backup video)

After the review: owners and order are in docs/PLAN.md, "After the review" (D34). Gurpreet: seconds stamp on the card and A4 now, then A3, A5, F2, F4, C1, C2, F5, no D6/D7 (D35). Siddeshwar: D6 and D7 in full after the 7:30 gate, then F1, F3, D5. PWA teammate: all E tasks. Data teammate: G1 to G4, G8, I1, I3.

Waiting until after the review: A3 (database), the cache half of A4, A5, C1 to C3, D5, E4, E5, E8, all of F.
All changes go through a pull request that Gurpreet merges (D27).

## A. Server and setup

### A1 · Create repo, `docs/PREP.md`, `.env.example`, `.gitignore`
- Status: review
- Type: Must
- Depends on: -
- Files: docs/PREP.md, README.md, .env.example, .gitignore
- Done when: First commit is pushed by 12:00 PM and `.env` is not in it

### A2 · API with stub answers for every endpoint
- Status: review
- Type: Must
- Depends on: A1
- Files: api/main.py
- Done when: Every route in section 5 returns sample data by 12:30 PM

### A3 · `db.py`: tables for checks, cases, events
- Status: review (Gurpreet): SQLite checks/cases/events; checks survive a restart (proven 11:43 PM)
- Type: Must
- Depends on: A1
- Files: api/core/db.py
- Done when: A check and a case survive a server restart

### A4 · `fallback.py` + `cache.py`
- Status: review (Gurpreet): speak, read_image, read_text (5:40 PM) and the photo cache (7:00 PM) done
- Type: Must
- Depends on: A2
- Files: api/core/fallback.py, api/core/cache.py
- Done when: With the Groq key removed, a check still answers through Gemini Flash-Lite; a repeated photo answers instantly

### A5 · `/api/health`, `/api/stats`
- Status: review (Gurpreet): live engine pings (free calls, cached 60 s), database state, stats from the database; proven with a wrong Groq key (12:35 AM)
- Type: Must
- Depends on: A3
- Files: api/main.py
- Done when: Health lists each engine as up or down; stats numbers match the database

### A6 · Seconds stamp and engine names on every result
- Status: review (fallback side: every read returns engine + seconds; A7 puts them on the CheckResult)
- Type: Must
- Depends on: A4
- Files: api/main.py, api/core/fallback.py
- Done when: Each `CheckResult` has `seconds` and `engines` filled

### A7 · Join the parts in `POST /api/checks`; results kept in memory
- Status: review (Gurpreet)
- Type: Must
- Depends on: A4, B1, B3, B5, D2
- Files: api/main.py, api/core/schemas.py, api/tests/test_pipeline.py, api/tests/test_smoke.py
- Done when: A photo or a text offer returns a real `CheckResult` (not the sample); `GET /api/checks/{id}` and `/api/audio/{id}.mp3` work until the server restarts; not-a-loan and unreadable inputs return status 422 with a Hindi message; `lender.match` is null
- Note: added in the 4:50 PM re-plan (D25, D26). The database (A3) replaces the in-memory store later.

## B. Reading and maths

### B1 · `extract.py`: photo → fields with Qwen (temperature 0, fences stripped, fields validated)
- Status: review (Gurpreet): synthetic ad read correctly; printed ads still to test
- Type: Must
- Depends on: A4
- Files: api/core/extract.py
- Done when: The 3 printed ads, photographed by phone, return correct fields

### B2 · Text input → fields with gpt-oss-20b
- Status: review (Gurpreet)
- Type: Must
- Depends on: A4
- Files: api/core/extract.py
- Done when: A pasted SMS offer returns fields

### B3 · `maths.py` + unit tests
- Status: done (built by Siddeshwar; checked by agent for Gurpreet 6:00 PM: hand-worked table, real runs)
- Type: Must
- Depends on: A1
- Files: api/core/maths.py, api/tests/test_maths.py
- Done when: 12 tests pass: normal, fee upfront, EMI, missing field, mismatch, zero days

### B4 · Cross-check and fill gaps
- Status: done (built by Siddeshwar; checked by agent for Gurpreet 6:00 PM: contradicting ad -> CANNOT_SAY, missing in-hand derived, real run)
- Type: Must
- Depends on: B3
- Files: api/core/maths.py, api/tests/test_maths.py
- Done when: A contradictory ad is flagged; a missing in-hand amount is derived and marked "derived"

### B5 · `verdict.py` with thresholds in a config file
- Status: done (built by Siddeshwar; checked by agent for Gurpreet 6:00 PM: threshold test, real verdicts)
- Type: Must
- Depends on: B3
- Files: api/core/verdict.py, api/core/config.py
- Done when: Changing a threshold changes the verdict without touching code

### B6 · Second reading by the other reader on mismatch
- Status: review (Gurpreet)
- Type: Must
- Depends on: B1, B4
- Files: api/core/extract.py
- Done when: A disputed field becomes "couldn't verify"; an agreed field is kept

### B7 · Not-a-loan detection
- Status: review (Gurpreet)
- Type: Must
- Depends on: B1
- Files: api/core/extract.py
- Done when: A photo of a menu gets a polite refusal, not a card

### B8 · Regex backup for text offers
- Status: review (Gurpreet)
- Type: Must
- Depends on: B2
- Files: api/core/extract.py, api/tests/test_extract.py
- Done when: With the text model switched off, "Loan Rs 5000. Fee Rs 500. Repay Rs 5600 in 7 days." still returns principal 5000, fees 500, repay 5600, days 7, and `engines.read` is "regex"
- Note: added in the 4:50 PM re-plan (D25).

### B9 · Warn when an offer asks for money before the loan (advance-fee fraud)
- Status: review (Gurpreet); bug fix B9c (12:25 AM): the AI's pay-first claim needs a pay word in the same sentence, and a fee is only dropped after that
- Type: Must (added 7:30 PM by the lead after the data teammate's scam texts, D36)
- Depends on: B1, B2
- Files: api/core/extract.py, api/main.py, api/tests/test_advance_fee.py
- Done when: "Pay ₹1,499 processing fee to release funds" -> next step DO_NOT_PAY_FIRST and the voice starts with the fixed "Savdhaan!" warning; a normal offer and a fee deducted from the loan get no warning

### B10 · Read "5 lakh", "2 crore", "50 hazaar", "5k" as rupees
- Status: review (Gurpreet)
- Type: Must (added 7:30 PM, D36)
- Depends on: B1, B2
- Files: api/core/extract.py, api/tests/test_advance_fee.py
- Done when: "₹5 lakh" -> 500000 from the AI path and the regex path, and is not dropped as an invented number

### B9b · Scam code rule in Devanagari Hindi, Bengali and Marathi words
- Status: review (Gurpreet): Devanagari Hindi, Bengali, Marathi words + । sentence split; real AI and code rule agree (12:05 AM)
- Type: Must
- Depends on: B9
- Files: api/core/extract.py, api/tests/test_advance_fee.py
- Done when: "पहले 1500 रुपये प्रोसेसिंग शुल्क भेजो", "আগে 1499 টাকা প্রসেসিং ফি পাঠান" and "आधी 999 रुपये नोंदणी शुल्क पाठवा" each trigger the warning even when the AI misses it; normal offers in those scripts do not

### B11 · Gemini as backup for SMS and voice when Groq is down
- Status: review (Gurpreet): drill with a wrong Groq key passed (12:45 AM): SMS and Hindi voice note answered by Gemini, numbers right
- Type: Must
- Depends on: B2, D6
- Files: api/core/fallback.py, api/tests/test_fallback.py
- Done when: with Groq failing (429 or no key), a pasted SMS is read by Gemini Flash-Lite (regex only as the last resort) and a Hindi voice note is transcribed by Gemini; engines show "gemini" (Hindi audio test passed at 8:00 PM: 2.4 to 3.1 s, digits right)

### B12 · Photo pay-first must be confirmed by the second reader
- Status: review (Siddeshwar, D45, D48): confirm_pay_first asks the other reader; agree within Rs 1 -> warning, else no warning and the fee stays; real run 2:05 AM (Gemini confirmed a synthetic scam ad)
- Type: Stretch
- Depends on: B9, B9c, B6
- Files: api/core/extract.py, api/tests/test_advance_fee.py
- Done when: a photo whose first reader claims "pay first" warns (and drops the fee) only if the other reader also reports it within Rs 1; otherwise no warning and the fee is kept; other reader down = no warning (D42 follow-up)

### B13 · Regex backup that knows Bengali / Marathi words
- Status: review (Siddeshwar, D45): bn / mr / Devanagari Hindi labels + Bengali digits + bn/mr/hi time units; real run 2:14 AM with the AI keys invalid (SMS now in docs/TESTING.md results)
- Type: Stretch of stretch
- Depends on: B8
- Files: api/core/extract.py, api/tests/test_extract.py
- Done when: the Bengali and Marathi SMS in docs/TESTING.md read correctly with the text model switched off

## C. Lender check and next step

### C1 · Load `rbi_dla.csv`; `lender.py` with RapidFuzz
- Status: review (Gurpreet): name + website match, clone check, list date; proven with a made-up directory + real AI (12:20 AM); real RBI CSV (G4) still missing
- Type: Must
- Depends on: A1, G4
- Files: api/core/lender.py, api/data/rbi_dla.csv, api/tests/test_lender.py
- Done when: A listed app returns FOUND with its lender; a made-up app returns NOT_FOUND; a near-miss spelling returns SIMILAR; a link or website in the SMS/ad is matched against the directory's website column too (D37); wording never says safe, illegal or fake

### C2 · `next_step.py`
- Status: review (Siddeshwar, D45): one next step per verdict x lender match x pay_first; all 48 combinations tested; real run 1:31 AM, one SMS per verdict
- Type: Must
- Depends on: B5, C1
- Files: api/core/next_step.py
- Done when: Every verdict maps to exactly one next step

### C4 · Speak the lender result (mentor feedback, D37)
- Status: review (Siddeshwar): speak.lender_sentence, hi exact, bn/mr drafts for the native-speaker OK; main.py wiring by Gurpreet
- Type: Must
- Depends on: C1 (shape only)
- Files: api/core/speak.py, api/tests/test_speak.py (Siddeshwar); api/main.py adds the sentence after the numbers (Gurpreet)
- Done when: FOUND / SIMILAR / NOT_FOUND each add one fixed sentence to the voice (Hindi; bn/mr after the native-speaker OK); nothing is added when lender.match is null; never "safe", "illegal" or "fake"

### C3 · NBFC list as a second source
- Status: review (Gurpreet, D51): NBFC list (8,502) and RBI cancelled-registration list (6,738) from Anam's G4 data; lender gets optional nbfc + warning; warning only on the exact name; voice, Telegram line and next step "ruko"; real run 4:20 AM (Alok Auto Credit). Needs Siddeshwar's look
- Type: Stretch
- Depends on: C1
- Files: api/core/lender.py
- Done when: Only if it loads in under 20 minutes

## D. Bot and voice

### D1 · Bot receives a photo and calls the API
- Status: review
- Type: Must
- Depends on: A2
- Files: bot/main.py
- Done when: A photo sent in Telegram returns the stub reply by 2:00 PM
- Note: bot/main.py skeleton exists (photo → API → text card); D1 = make it robust + wire audio after D2.

### D2 · `speak.py`: template sentence + edge-tts audio
- Status: done (built by Siddeshwar; checked by agent for Gurpreet 6:00 PM: real MP3 in 1.5 to 3 s, numbers match the card)
- Type: Must
- Depends on: B3
- Files: api/core/speak.py
- Done when: An MP3 is produced in under 5 seconds; numbers match the card

### D3 · Bot sends formatted text + MP3
- Status: review (Siddeshwar; fixes in #11: 45 s wait, Indian commas, tests). Card + MP3 proven through the real API with Telegram faked; real Telegram with the 3 printed ads still to do
- Type: Must
- Depends on: D1, D2
- Files: bot/main.py
- Done when: Both arrive for all 3 printed ads; with voice switched off, the text still arrives

### D4 · Bot accepts pasted text offers
- Status: review (Siddeshwar). Pasted SMS proven through the real API with Telegram faked; real Telegram still to do
- Type: Must
- Depends on: B2, D1
- Files: bot/main.py
- Done when: A pasted SMS returns a reply

### D5 · Bot: forward a message → harassment event; send the PDF back
- Status: review (Siddeshwar): forward or /log -> case event -> Hindi rules -> PDF; the PDF route is live since #37
- Type: Must
- Depends on: F2, F3
- Files: bot/main.py
- Done when: A forwarded message creates a case event and the PDF arrives in the chat

### D6 · Voice-note input with Whisper
- Status: review (Siddeshwar, D35): server side + bot side built; proven with the real API and real Whisper (Telegram faked); real Telegram voice note still to do
- Type: Stretch
- Depends on: D3, B2
- Files: bot/main.py (Siddeshwar); api/core/fallback.py, api/core/extract.py, api/main.py, api/core/schemas.py (Gurpreet)
- Done when: A spoken offer in Hindi returns a reply; number words become digits through gpt-oss-20b (D22); engines.listen = "whisper" (D33). Only after the 7:30 gate

### D7 · Bengali and Marathi voice (was Kannada; changed 6:50 PM, D32)
- Status: review (Siddeshwar, D35): server side + bot /bhasha built and proven with the real API; merge only after native-speaker approval of the bn / mr sentences
- Type: Stretch
- Depends on: D2
- Files: api/core/speak.py, bot/main.py (Siddeshwar); api/main.py, api/core/config.py, api/core/fallback.py (Gurpreet)
- Done when: With lang bn or mr, the same check returns the MP3 in that language (bn-IN-TanishaaNeural, mr-IN-AarohiNeural), numbers match the card; a native speaker approved each sentence. Templates in docs/PLAN.md. Last; only after the 7:30 gate

### D8 · Bengali/Marathi listening (voice notes in those languages)
- Status: review (Siddeshwar, D45): lang reaches Whisper + the Gemini backup; bn/mr digit examples; real run 2:09 AM with edge-tts bn/mr speech (correct numbers); a real native speaker's recording still to do
- Type: Stretch
- Depends on: D6, D7
- Files: api/core/fallback.py, api/core/extract.py, api/main.py (one argument), tests (the bot already sends lang; no bot change needed)
- Done when: a Bengali and a Marathi voice note with /bhasha set give the right numbers on the card

### D9 · Bot tidy: one short line on a network blip
- Status: review (Siddeshwar, D45): error handler registered; network blip / timeout -> one line, other errors -> one line with the type, token never logged; proven through the real telegram error dispatch 1:37 AM
- Type: Stretch
- Depends on: D1
- Files: bot/main.py
- Done when: a dropped Telegram connection logs one line ("network blip, retrying"), not a traceback, and the bot keeps working

### D10 · Cached answers say "pehle se jaancha hua" instead of "0.0 sec"
- Status: review (Siddeshwar, D45): cached: true -> "⏱ pehle se jaancha hua"; real run 1:59 AM, ai_ad3 sent twice: 3.2 sec, then "pehle se jaancha hua"
- Type: Stretch
- Depends on: A4
- Files: bot/main.py
- Done when: a result with cached: true shows "⏱ pehle se jaancha hua" on the card

### D11 · Card text in Bengali/Marathi too
- Status: todo (Siddeshwar) - stretch of stretch; native-speaker OK first
- Type: Stretch of stretch
- Depends on: D7
- Files: bot/main.py
- Done when: with /bhasha bn or mr the card labels are in that language (native-speaker OK first)

### D12 · WhatsApp via Twilio sandbox (D39)
- Status: dropped (lead, 9:15 PM, D41): WhatsApp stays out of scope (D11)
- Type: Stretch of stretch
- Depends on: every Must and Stretch task passed
- Files: a new bot/whatsapp.py (Siddeshwar); reuses POST /api/checks
- Done when: a photo sent to the Twilio sandbox number gets the card text and the MP3; Telegram stays the main demo; stop at 3:30 AM even if unfinished

## E. Helper web app

### E1 · Vite + Tailwind + shadcn setup, colour tokens for light and dark, 4 empty routes
- Status: review
- Type: Must
- Depends on: A1
- Files: web/ (setup files)
- Done when: All routes open; tokens exist for both themes

### E2 · The Raju card component
- Status: review (Tejaswini)
- Type: Must
- Depends on: E1
- Files: web/src/components/RajuCard.tsx
- Done when: Renders the sample `CheckResult` correctly on a phone-width screen, including grey "couldn't verify" state

### E3 · `/check` with helper details and manual entry
- Status: review (Tejaswini)
- Type: Must
- Depends on: E2, A2
- Files: web/src/pages/Check.tsx
- Done when: A photo uploaded from a phone returns the card; details table matches the API

### E4 · `/cases` list
- Status: review (built by agent for Gurpreet, 6:00 AM, taking over from Tejaswini): cards with lender, borrower, route badge, "Day N (of 30)", rules seen, message count, newest first; empty and server-off states kept
- Type: Must
- Depends on: E1, F2
- Files: web/src/pages/Cases.tsx
- Done when: Shows cases with route badge and day counter

### E5 · `/cases/:id` detail: timeline, rule badges, log dialog, PDF button, complaint draft, verify line
- Status: review (built by agent for Gurpreet, 6:00 AM, taking over from Tejaswini): timeline newest first with named rule badges and masked 12-digit numbers, "Log a threat" dialog (appears without reload, toast with rules), Evidence PDF, Verify record, route + day, rules legend; tested with the real API
- Type: Must
- Depends on: E4, F3
- Files: web/src/pages/CaseDetail.tsx
- Done when: A new event appears without a page reload; PDF downloads; verify shows ✓

### E6 · Manifest so the app can be added to a home screen
- Status: review (Tejaswini)
- Type: Must
- Depends on: E1
- Files: web/public/manifest.json, icons
- Done when: Manifest has name, icons (192 and 512 px), start URL, display mode
- Note: moved into tonight's PWA work (D27). Also allowed: web/index.html (manifest link, theme-color, apple-touch-icon, viewport-fit). Added done when: "Add to home screen" in Chrome on a phone opens /check without the browser bar.

### E7 · Raju mode (details hidden, big camera and play buttons)
- Status: dropped (lead, 6:20 AM, D53): removed from the app; Raju's main door is the Telegram bot (forward, paste, speak or photo); the PWA is the helper's tool
- Type: Stretch (first stretch)
- Depends on: E3
- Files: web/src/pages/Check.tsx
- Done when: A person can complete a check without reading a word

### E8 · Phone-width, empty-state and error-state pass
- Status: review (Tejaswini)
- Type: Must
- Depends on: E3, E4, E5
- Files: web/src/
- Done when: Every page looks right at 400 px wide, with no data and with the server off

### E9 · `/check`: text box, audio player, loading / error / not-a-loan states
- Status: review (Tejaswini)
- Type: Must
- Depends on: E2
- Files: web/src/pages/Check.tsx, web/src/lib/api.ts
- Done when: A pasted SMS offer returns the card; the MP3 plays on a phone; a 422 answer shows its Hindi message; with the server off the page says so; the lender line is hidden when `lender.match` is null
- Note: added in the 4:50 PM re-plan (D25). E7 (Raju mode) is also in scope for the review.

## F. Evidence and harassment

### F1 · `harass.py`: rules H1–H6, text labelling with keyword backup
- Status: review (Siddeshwar): H1-H6, AI + keyword safety net, 10/10 real samples
- Type: Must
- Depends on: A4
- Files: api/core/harass.py, api/tests/test_harass.py
- Done when: The 10 samples get exactly the expected rules; the polite 11 AM reminder matches none

### F2 · Events endpoint with hash chain
- Status: review (Gurpreet): real cases/events, hash chain, rules from F1, day counter; chain proven across a restart (11:52 PM)
- Type: Must
- Depends on: A3, F1
- Files: api/main.py, api/core/db.py
- Done when: Each event stores its hash and the previous hash

### F3 · `evidence.py`: PDF with timeline, rules, hashes, masking, complaint draft
- Status: review (Siddeshwar): build_pdf + mask + hash helpers; served at /api/cases/{id}/evidence.pdf since #37 (Gurpreet); real PDF checked 12:35 AM
- Type: Must
- Depends on: F2
- Files: api/core/evidence.py
- Done when: A forwarded message becomes a PDF in under 60 seconds; a 12-digit number is masked

### F4 · Verify endpoint
- Status: review (Gurpreet): real chain check; a hand-edited threat makes verify false (proven 1:01 AM)
- Type: Must
- Depends on: F2
- Files: api/main.py
- Done when: Editing one stored entry by hand makes verify fail

### F5 · Route chooser and day counter
- Status: review (Gurpreet): one route per case from the RBI match (linked check, else the lender name) + \"day N of 30\"; printed in the PDF (proven 1:04 AM)
- Type: Must
- Depends on: C1, F2
- Files: api/core/next_step.py
- Done when: Regulated lender → grievance officer route with "Day N of 30"; unlisted app → Sachet + cybercrime route

### F6 · Complaint letter addressee follows the route
- Status: review (Siddeshwar, D45): addressee from the F5 route; tests per route; real PDFs 1:34 AM (ZapCash -> Sachet, PaisaTurant -> grievance officer)
- Type: Must (small)
- Depends on: F3, F5
- Files: api/core/evidence.py, api/tests/test_evidence.py
- Done when: grievance-officer route -> letter to the lender's Grievance Redressal Officer; Sachet route -> letter to the Sachet portal / National Cyber Crime Reporting Portal; unsure route -> both; English only (D44)

## G. Testing and data

### G1 · 10 detailed synthetic offer images with expected answers (was 30 offers; D52)
- Status: review (Siddeshwar, D52): 10 images + demo_pack.json, answers written before any run; real run K = 0, 9 of 10 exact (01 blocked by finding F-2), see docs/progress/2026-11-14_0500_G-demo-pack_siddeshwar.md
- Type: Must
- Depends on: -
- Files: api/data/offers/demo/01.png..10.png, api/data/offers/demo_pack.json, scripts/make_demo_pack.py
- Done when: 10 detailed images with expected answers (D52); answers were written before any run

### G2 · 5 harassment samples with expected rules (was 10; D52)
- Status: review (Siddeshwar, D52): 5 samples; real run 5 of 5 rules exact, PDF masks the Aadhaar, /verify ok
- Type: Must
- Depends on: -
- Files: api/data/harassment/samples.json
- Done when: 5 samples (D52) with expected rules written before any run

### G3 · 3 demo ads printed in colour, two copies each (before the event)
- Status: review (Anam): ai_ad1-3.png + demo_expected.json merged (#19); printing still to do
- Type: Must
- Depends on: G1
- Files: (paper)
- Done when: In the folder
- Note (D52, Siddeshwar, 5:25 AM): ai_ad1-3.png and demo_expected.json were removed with the old demo data. Print the demo-pack images instead: api/data/offers/demo/02.png (LIVE 1), 03.png (scam warning), 08.png, 09.png, 10.png (LIVE 2) at A5, two copies each; answers in api/data/offers/demo_pack.json.

### G4 · RBI directory saved as CSV with its date (before the event)
- Status: review (Anam): RBI DLA + NBFC + cancelled lists as CSV via scripts/build_ledger.py
- Type: Must
- Depends on: -
- Files: api/data/rbi_dla.csv
- Done when: File exists with app and lender columns

### G5 · Independent "done when" checks
- Status: doing: B3, B4, B5, D2 checked 6:00 PM by agent for Gurpreet; Gurpreet's tasks (A6, A7, B1, B2, B6, B7, B8) need someone else
- Type: Must
- Depends on: the task being checked
- Files: (no code)
- Done when: Every must-task above is checked by someone who did not build it

### G6 · Full 30-offer run, paced
- Status: review (agent for Gurpreet, 7:22 AM): run on the 15-offer demo pack instead of 30 (D52): 15 of 15 as expected, K = 0, median 2.3 s, after the sanity-rule fix for image 04 (docs/TESTING.md)
- Type: Must
- Depends on: B1–B7, C1, G1
- Files: api/tests/run_offers.py, results file
- Done when: Results table filled; K (wrong numbers shown as verified) is known

### G7 · Kill-switch drill at 1:00 AM
- Status: review (agent for Gurpreet, 7:12 AM): wrong Groq key -> Gemini answers; voice off -> card arrives; bot stopped -> web works; Wi-Fi to hotspot NOT drilled
- Type: Must
- Depends on: A4, D3
- Files: (no code)
- Done when: All four drills in section 13 pass

### G8 · 5 SMS-style text offers with expected numbers
- Status: review (Siddeshwar, D52): 5 SMS; real run K = 0, every number exact
- Type: Must
- Depends on: -
- Files: api/data/offers/sms_demo.json
- Done when: 5 SMS (D52); expected in_hand, repay_total, tenure_days and extra were worked out by hand before any run
- Note: added in the 4:50 PM re-plan (D25). D52: the old demo ads and `demo_expected.json` are removed; the images' answers are in `api/data/offers/demo_pack.json` (G1).

## H. Public website (D47): /, /how, /partners, 404. Separate layout, never linked from the PWA; `motion` allowed here

### H1 · Split hero with the real card in a phone frame; top bar with theme toggle
- Status: review (Gurpreet): full-width type hero + pinned scroll story (ad -> AI reads -> maths.py -> answer card), desktop first; static version on small screens and with reduced motion
- Type: Stretch
- Depends on: E2
- Files: web/src/pages/Landing.tsx
- Done when: Looks right in light and dark, on phone and laptop

### H2 · Live numbers from `/api/stats`
- Status: review (Gurpreet): live numbers from /api/stats with count-up, refreshed every 15 s; loading, empty and server-off states
- Type: Stretch
- Depends on: A5, H1
- Files: web/src/pages/Landing.tsx
- Done when: Numbers change after a new check

### H3 · Story, how it works, who it helps, limits, footer
- Status: review (Gurpreet): scam wall with the Savdhaan stamp, the two big numbers, what it catches, call to action, footer
- Type: Stretch
- Depends on: H1
- Files: web/src/pages/Landing.tsx
- Done when: Present; if time is short, these are the first to drop

### H4 · `/partners`: the page for NGOs and bank mitras
- Status: review (Gurpreet): /partners: who it is for, what a helper gets, the commission idea labelled "proposed pilot model, not built yet", link to the app and the public repo; no forms, no login
- Type: Stretch
- Depends on: H1
- Files: web/src/pages/Partners.tsx, web/src/site/
- Done when: who it helps, what a partner does, the bank-mitra commission idea labelled as a proposed pilot (not built), a mail-link call to action; no forms, no login

### H5 · `/how`: how it works, proof and limits
- Status: review (Gurpreet): /how: three jobs kept apart, the five lines of maths with the demo numbers, the fallback table, measured numbers, six limits
- Type: Stretch
- Depends on: H1
- Files: web/src/pages/How.tsx, web/src/site/
- Done when: "the AI reads, Python calculates, a second AI re-checks" in 3 steps; test count and measured seconds from docs/TESTING.md; limits (synthetic ads, no real users yet, "not found" is never "illegal")

### H6 · Custom 404 page
- Status: review (Gurpreet): custom 404 in the site's style, shows the address it could not find, links home and to the app
- Type: Stretch
- Depends on: H1
- Files: web/src/pages/NotFound.tsx
- Done when: an unknown address shows "Yeh page nahi mila" in the site's style with a link home, in light and dark

### H7 · QR code to the PWA
- Status: review (Gurpreet): QR for <this address>/check drawn in the browser (no ?mode=raju since E7 was dropped, D53)
- Type: Stretch
- Depends on: H1; E7 for Raju mode
- Files: web/src/site/QrLink.tsx
- Done when: the website shows a QR for <this address>/check?mode=raju (Raju) and /check (bank mitra), drawn in the browser, and a phone on the same Wi-Fi opens the page

### H8 · `/join`: the call-to-action page for foundations, NGOs and other backers
- Status: review (Gurpreet): inverted opening, sideways-scrolling "three ways to back it", a role picker that writes the message, copy or send as a pre-filled public post on the repo
- Type: Stretch (added 2:25 AM by the lead, D47)
- Depends on: H1
- Files: web/src/pages/Join.tsx, web/src/site/shell.ts, web/src/site/SiteLayout.tsx, web/src/App.tsx
- Done when: a visitor can pick who they are, read a ready message and copy it or open it as a pre-filled post; no invented contact details or costs; nothing claimed as running; no forms, no login

## I. Pitch and demo

### I1 · Mentor questions for both rounds
- Status: doing (Anam): round 1 done at the 7:30 PM review
- Type: Must
- Depends on: -
- Files: (notes)
- Done when: 3 risky questions written before each round

### I2 · Deck in the framework order (section 14)
- Status: todo (Anam + Gurpreet)
- Type: Must
- Depends on: G6 for the numbers
- Files: (deck)
- Done when: 8–9 slides, real numbers filled in after the test run

### I3 · Backup video
- Status: todo (Anam; full video by 3:00 AM)
- Type: Must
- Depends on: D3
- Files: (video)
- Done when: A 60-second clip at 7:30 PM; a full run at 3:00 AM

### I4 · Roadmap-vs-actual slide
- Status: todo (Anam + Gurpreet)
- Type: Must
- Depends on: -
- Files: (deck)
- Done when: Deck's 5 blocks beside real commit times

### I5 · README
- Status: todo (Gurpreet)
- Type: Must
- Depends on: -
- Files: README.md
- Done when: What it is, how to run it, test results, limits, credits for libraries and APIs

### I6 · Three timed rehearsals
- Status: todo (everyone)
- Type: Must
- Depends on: I2
- Files: (no code)
- Done when: Under 5:00 each, with the fallback moves practised once

## Acceptance tests for the 4 core features (the 12:30 AM gate)

- Snap & hear: the 3 printed ads, photographed on a phone in Telegram, each return Hindi audio + the text card. With the Groq key removed, Gemini Flash-Lite still answers. With voice switched off, the card still arrives.
- Rupee receipt: 12 maths tests pass. Across the 30 offers, no wrong number is ever shown as verified.
- Official next step: listed app -> FOUND with lender; made-up app -> NOT_FOUND; near-miss -> SIMILAR. Each verdict gives exactly one next step.
- Harassment log: 10 samples get the expected rules. A forwarded message becomes a PDF in under 60 seconds. Editing a stored entry makes verify fail. A 12-digit number is masked.

## Left at 2:45 AM, 14 Nov, and how to merge everything (check by agent for Gurpreet)

This section is at the END of the file on purpose: the open PRs change lines near the top, so adding here causes no merge clash.

### What was checked
- All 11 open PRs merged together in a throwaway copy of main: **571 backend tests pass**, the web app builds, lint is clean (two harmless "fast refresh" notes). CI is green on every PR.
- Siddeshwar's list from D45 has 9 tasks. **7 are built**, each in its own PR with tests and a real run written in its progress file: C2 #42, F6 #43, D9 #44, D10 #47, B12 #48, D8 #50, B13 #51. The code of C2, B12 and F6 was read against the rules: sentences are fixed and written by code; no "safe", "illegal" or "fake"; a second reader that fails means no warning and the fee stays; with the RBI list empty, the cost verdict picks the next step.
- **2 are not built, correctly:** C3 needs `api/data/rbi_nbfc.csv` from Anam (not there); D11 needs a native speaker's OK first.
- After merging, someone other than Siddeshwar sets C2, F6, D9, D10, B12, D8, B13 to done (G5).

### How to merge, in this order
1. **Siddeshwar's backend, oldest first:** #42, #43, #44, #47, #48, #50, #51. Tested: all clean in this order.
2. **Tell the agent "backend merged".** It merges main into the branch of #45 and fixes the one clash: `docs/DECISIONS.md`, where both sides added rows at the bottom (D46, D47 and Siddeshwar's D48). All three rows are kept, in number order. #46, #49 and #52 are built on #45, so they pick up the fix.
3. **The website:** #45, then #46, then #49, then #52. Each one is built on the one before, so GitHub shrinks the next one as you go.
4. **This task-list PR:** any time.

Never "Accept both" on a code clash. The DECISIONS.md clash is two sets of new table rows, so keeping both is correct there.

### What is left, biggest risk to the demo first
| # | Task | Owner | Why it matters | Needed by |
|---|---|---|---|---|
| 1 | G4: RBI directory as CSV | Anam | `rbi_dla.csv` has only its header. Every check says "not checked", so core feature 3 (FOUND / SIMILAR / NOT_FOUND) cannot be shown and its acceptance test fails. Unblocks C3 too | 3:30 AM |
| 2 | E2-E9: the web app | Tejaswini | Nothing pushed yet. `/check`, `/cases` and `/cases/:id` are still the setup placeholders, and the website's "Open the app" button and QR (`/check?mode=raju`) lead there. The Telegram bot (the main demo) works without them | Decide at 4:00 AM: if nothing is pushed, a minimal `/check` with the Raju card from the API before the 5:00 AM freeze |
| 3 | G2: 10 harassment samples | Anam | `api/data/harassment/` is empty; core feature 4's acceptance test needs them | 3:30 AM |
| 4 | G1: 30 offers (3 so far), G8: 5 SMS (3 so far) | Anam | G6 needs them | 3:30 AM |
| 5 | G6: full 30-offer run; G7: kill-switch drill | Gurpreet | Proves K = 0 and the backups; G7 was due at 1:00 AM | 4:30 AM |
| 6 | Native-speaker check of the Bengali and Marathi sentences | Siddeshwar finds one | Needed before "Bengali and Marathi" is said on stage; also unblocks D11 | before judging |
| 7 | I2 deck, I3 backup video (due 3:00 AM), I4 roadmap slide, I5 README, I6 three rehearsals | Anam + Gurpreet, everyone for I6 | Judging starts around 9:00 AM | I3 now; rest after 5:00 AM |

The website tasks H1-H8 are built and in review inside #45, #46, #49 and #52; they read "todo" on main only until those merge.

After 5:00 AM (D46): bug fixes, wording and rehearsal only. No new features.

## After the hackathon (from 16 Nov 2026; CHANGELOG [Unreleased])
| ID | Task | Status | Decision / PR |
|---|---|---|---|
| P1 | Website shows a QR (vendor halftone) instead of opening the app on a laptop; app Home at /app; theme sync; /how fits phones | done | D57, #68 |
| P2 | Database on Neon Postgres; cache and MP3 survive a Render restart | done | D58, #69 |
| P3 | Private 8-digit case codes, `/helper`, no list of every case, masked phone, bot memory in the database; no PDF in Telegram | done | D59, #70 |
| P4 | Threat type, up to 3 photos per threat, PDF in parts, close a case | done | D60, #71 |
| P5 | Docs refresh after D60 (this file, ARCHITECTURE, README, CLAUDE, AGENTS, RUNBOOK, TESTING, START_HERE) | review | this PR |
| P6 | Local Vite dev server shows a blank page ("Invalid hook call"), also on main | todo | separate PR |
| P7 | Rate-limit wrong case-code guesses | review | D62, with P11 |
| P10 | Lock the bot-only routes (X-Bot-Key), remove the list of every check, size caps on a check, health re-check floor | review | D61, this PR |
| P11 | Daily usage limits per Telegram chat and per phone; limit on wrong case codes (P7) | review | D62, this PR |
| P12 | The helper app works on phones only (a laptop sees the QR) | review | D63, this PR |
| P13 | "Try it on Telegram" on the website, one-tap demo in the bot, bot profile script | review | D64, this PR |
| P14 | README rewrite (about, limits, team credits), v2.0.0 | review | this PR |
