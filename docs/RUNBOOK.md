# RUNBOOK.md: running and recovering

## First-time setup on any laptop
```
git clone <repo-url> && cd <repo>
copy .env.example .env        (Mac/Linux: cp)   then fill in YOUR OWN keys
python -m venv .venv
.venv\Scripts\activate        (Mac/Linux: source .venv/bin/activate)
pip install -r api/requirements.txt
cd web && npm install && cd ..
```
Builders use their own Gemini and Groq keys and the TEST bot token. Only the server laptop uses the DEMO bot token.

## Run (three terminals)
| What | Command | Notes |
|---|---|---|
| API | `uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload` | drop --reload on the demo laptop |
| Bot | `python -m bot.main` | long polling; one program per bot token |
| Web | `cd web && npm run dev -- --host` | Vite proxies /api to localhost:8000. If the page stays blank ("Invalid hook call" in the console, a known local issue since 16 Nov), use `npm run build && npx vite preview --port 5173 --host` instead: same proxy, production build |
Health check: open http://localhost:8000/api/health (add `?fresh=true` to re-check now; at most once in 10 s, D61). It shows each engine (Groq, Gemini, edge-tts) up or down with the reason, `can_read_photos`, `can_speak` and the database. Check it before going on stage

## Phones on the same network
- Laptop address: `ipconfig` -> IPv4 Address. Phone opens `http://<address>:5173`.
- Can't connect: allow Python/Node in Windows Firewall, set the network to Private, or put laptop and phone on one phone hotspot (venue Wi-Fi may block device-to-device).
- Camera button and audio work on plain http. "Add to home screen" needs HTTPS; not needed for the demo.

## Hosting (Render API + bot, Vercel web, Neon database)
- API + bot: Render Web Service `karzsamjho-api` -> https://karzsamjho-api.onrender.com (health: /api/health).
  Build `pip install -r api/requirements.txt`; start `sh -c "python -m bot.main & uvicorn api.main:app --host 0.0.0.0 --port $PORT"`; Free.
  Environment: the keys from the local .env, TELEGRAM_BOT_TOKEN (the demo bot), API_URL (its own address), DATABASE_URL (Neon), PYTHON_VERSION=3.12.7.
  The bot runs here; do NOT also run it on a laptop with the same token (two programs polling one token fight over messages).
  Bot commands (BotFather /setcommands): start, bhasha, log, helper.
  Bot profile (about, description, picture, D64): `python scripts/set_bot_profile.py` shows the words; `--apply` sets them on the LIVE bot whose token is in .env.
  The website's Telegram button opens `?start=demo`; if it shows the Hindi welcome instead of the demo, Render still runs an older version of the bot.
  Keys live only in Render's dashboard, never in the repo.
- Web: Vercel project, Root Directory `web`, Vite, build `npm run build`, output `dist`, Node 22.
  `web/vercel.json` forwards /api/* to the Render API (checks, audio, PDFs; no CORS) and sends every other path to index.html.
- Database (D58): Postgres on Neon (free, Singapore, same region as Render). Render's env has DATABASE_URL = Neon's
  pooled connection string (secret; also in the local .env). Checks, cases and events live there, so a Render
  restart or redeploy no longer loses them. Render's disk still resets (cache files, MP3s), but a repeated photo
  is found in the database (no AI call) and a missing MP3 is made again from the stored sentence on first play.
  UptimeRobot pings /api/health every 5 min; health reads the database, so Neon stays awake too.
  Without DATABASE_URL the API uses the SQLite file (local work, tests).
- Test on Postgres: set KS_TEST_DATABASE_URL to Neon's DIRECT (non-pooler) string and run pytest; every table goes
  in a throw-away schema test_<random> that is dropped at the end. The normal pytest run never touches Neon.
- Install as an app (HTTPS): Android Chrome -> "Install app" or menu > Install app / Add to Home screen; iPhone Safari ->
  Share > Add to Home Screen; laptop Chrome/Edge -> install icon in the address bar. The website's QR is a fixed picture made by scripts/make_qr.py and always opens https://karzsamjho.vercel.app/app (D57); the installed app starts on /app.
- Fallback: the laptop setup (Run, above) still works unchanged.

## When something breaks
| Symptom | Fix |
|---|---|
| Telegram "Conflict: terminated by other getUpdates" | Another program is polling the same token. Stop all other bots/test scripts |
| Groq 429 | Expected at times; fallback should switch to Gemini. If it doesn't, check fallback.py |
| Gemini 429 / RESOURCE_EXHAUSTED | Daily or per-minute quota; Qwen should answer; daily quota resets 1:30 PM IST |
| 503 "high demand" | Provider busy; fallback handles it; retry later |
| edge-tts error | Internet issue; the card is still sent; check hotspot |
| The laptop shows "The helper app works on your phone" instead of the app | Meant (D63): the helper app is for phones. To work on it on a laptop: Chrome or Edge, F12, the phone icon ("Toggle device toolbar"), then reload. A real phone on the same network opens `http://<laptop address>:5173/app` |
| Web can't reach API | Check the Vite proxy and that the API runs with --host 0.0.0.0 |
| `ModuleNotFoundError` | venv not active, or `pip install -r api/requirements.txt` |
| Everything slow | Check network; switch to hotspot; demo uses cached ads |
| Bot forgets the language or the case after a restart; API log shows 403 on `/api/telegram/...` | The bot and the API must have the SAME `TELEGRAM_BOT_TOKEN`: the bot's key (X-Bot-Key, D61) is made from it. On Render they run in one service, so this only happens when a laptop bot talks to a server with another token |
| Bot says "Server abhi band hai" | The API is not running, or API_URL in .env points elsewhere. The bot waits up to 45 s (from the config timeouts) before saying this |
| Old checks gone | Checks are in `karzsamjho.db` (A3). If it was deleted or DB_PATH changed, old checks are gone; new ones still work. Never delete it before the demo |
| A photo says "Photo saaf nahi hai" | Both readers failed or nothing readable; check the API log for `read_image: engine=... failed (...)` lines (type and status only) |
| A photo keeps giving an old answer | It is cached by its exact bytes (A4). To read it fresh, stop the API and delete that photo's file in `cache/` (or the whole folder). Never delete `audio/` while cached results point at it; a missing MP3 is made again anyway |
| What did the team do last? | `python scripts/show_progress.py` (newest progress entries, D43) |
| Where is the evidence PDF? | Not in Telegram any more (D59). The borrower sends `/helper`; the helper types the code in the app (Cases) and taps Evidence PDF |
| A helper cannot find a case | Cases are never listed (D59). Ask the borrower for the code (`/helper` in Telegram); a case made in the app shows its code at the top of the case page |
| "Yeh case band ho chuka hai" | The case was closed (D60). Start a new case; in Telegram the next forwarded threat opens one by itself |
| "Aaj ki limit poori ho gayi" / "Thoda ruko" / "Aaj bahut saare check ho chuke hain" | A usage limit (D62): 10 new photo or voice checks a day and 3 a minute per person, 40 a day for all web callers together. It ends by itself (next minute / midnight IST). To change a number set `LIMIT_AI_PER_DAY`, `LIMIT_AI_PER_MINUTE`, `LIMIT_WEB_AI_PER_DAY` (all in `.env.example`) in Render's environment and redeploy. API log: lines starting `limits` |
| "Bahut baar galat code likha gaya" | 10 wrong case codes in one hour from one person (D62). Wait for the next hour; a case that is already open keeps working |
| Is every web user counted as ONE person? | Look at the API log lines `limits usage: ip:xxxxxxxx counted ...` from two different phones. The 8 letters must differ. If they are the same, the proxy in front is not passing the caller's address: raise `LIMIT_AI_PER_DAY` until that is fixed |
| How many Groq photo reads are left? | API log lines `read_image: engine=qwen ok ... remaining_tokens=... remaining_requests=...` |

## Network switch-over
1. Turn off Wi-Fi, join hotspot. 2. Restart nothing; the bot reconnects. 3. Phones must use the laptop's NEW address. 4. Check /api/health.

## Server laptop rules (hackathon history)
During the hackathon one laptop was the server. Since 14 Nov the API and bot run on Render and the data is on Neon, so no laptop needs to stay on.

## Keys
- Never commit .env or paste keys in chats. If a key leaks, delete it in the provider console and make a new one.
