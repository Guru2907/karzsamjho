<img src="docs/media/bot-picture.png" alt="KarzSamjho: a rupee sign with sound waves" width="96">

# KarzSamjho

**Loan lene se pehle, suno.** (Before you take a loan, listen.)

[**Try the one-tap demo in Telegram**](https://t.me/karzsamjho_demo_bot?start=demo) · [Website](https://karzsamjho.vercel.app) · [Changelog](CHANGELOG.md) · [Releases](https://github.com/Guru2907/karzsamjho/releases)

## About
Raju sells vegetables. He uses WhatsApp and UPI, but he cannot read loan terms. An ad says "₹5,000 in 5 minutes"; it does not make clear that he gets ₹3,800 and must pay back ₹5,000 in 7 days.

KarzSamjho tells him. He sends a photo of the offer and hears, in Hindi, what he gets, what he repays and how much extra that is. If a lender harasses him, his messages and calls become a dated evidence file with the right place to complain.

Built by Team Y2K Devs in about 21 hours at COLOSSUS 3.0 (13-14 Nov 2026, FinTech track), and developed further since then.

## Try it
| What | Where |
|---|---|
| **One-tap demo** | [Open the bot](https://t.me/karzsamjho_demo_bot?start=demo) and tap Start. You get a sample loan ad, the card, the Hindi voice and what it means in English |
| **Telegram bot** | [@karzsamjho_demo_bot](https://t.me/karzsamjho_demo_bot). Send your own loan photo, SMS or voice note |
| **Website** | [karzsamjho.vercel.app](https://karzsamjho.vercel.app) |
| **Helper app** | [karzsamjho.vercel.app/app](https://karzsamjho.vercel.app/app) on a phone; it can be installed. A laptop shows a QR to scan |

No sign-up anywhere. Everything runs on free hosting, so the first answer after a quiet time can take up to a minute.

## What it does
- **Snap and hear.** A photo, a pasted SMS or a voice note becomes a simple card and a voice in Hindi, Bengali or Marathi (`/bhasha`). It warns when an offer asks for money before the loan.
- **Rupee receipt.** In hand, to repay, days, extra. The AI only copies the printed numbers; Python does the maths.
- **Official next step.** Is the lender in RBI's published lists? The answer always carries the list date, then gives one next action.
- **Harassment log.** The borrower forwards threats and gets a private 8-digit case code. A helper opens the case with it and adds calls and photos. The record is matched to RBI's recovery rules and becomes an evidence PDF with a complaint draft. Editing a stored entry makes "verify" fail.

## Who uses what
| Person | Tool |
|---|---|
| **Borrower** (Raju) | The Telegram bot: send an offer, listen, forward threats, `/helper` for the case code |
| **Helper** (bank mitra, NGO, family) | The phone app: check an offer for someone, open a case with the code, log calls and photos, get the PDF, close the case |
| **Funders and partners** | The website |

## Usage limits
KarzSamjho runs on **free AI plans**. The main one reads about 80 loan photos a day for everyone together, so there are limits to keep it fair. **If you reach one, nothing is broken.** You see a short Hindi message, and it works again after the time shown here.

| What | Limit | Works again |
|---|---|---|
| New photo or voice checks, one person | 10 a day | Midnight (IST) |
| New photo or voice checks, one person | 3 a minute | After a minute |
| SMS (text) checks, one person | 30 a day | Midnight (IST) |
| New photo or voice checks, all phone-app users together | 40 a day | Midnight (IST). The Telegram bot keeps working |
| Wrong case codes, one person | 10 an hour | The next hour |
| New harassment cases, one person | 10 a day | Midnight (IST) |
| Entries on one case | 50 a day | Midnight (IST) |
| Size of one check | Photo 12 MB, voice note 2 MB (1 minute in Telegram), text 2,000 characters | Send a smaller one |

- **A photo that was checked before is free.** It is answered from memory and never counts. So is the one-tap demo, after its first run.
- **"One person"** is one Telegram chat, or one internet address in the phone app. People on the same Wi-Fi can share one count.
- **Why no login?** Someone who cannot read should not have to fill in a form. The limits do the job instead.
- **Running your own copy?** Every number except the sizes is a setting: see `LIMIT_*` in [.env.example](.env.example).

## How it works
```
photo / SMS / voice note
   -> AI reads the printed numbers      (Qwen on Groq; Gemini as backup)
   -> Python checks the sums            (they don't add up? a second AI reads the photo again)
   -> Python does the maths             (still unclear? "couldn't verify", never a guess)
   -> RBI lists: is the lender there?
   -> card + voice + one next step
```
More in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Results
- **704 automated tests**, run on every pull request without internet. (625 at the hackathon.)
- **15 of 15** demo offers gave the expected answer with the real AI services, 2 of them correctly "couldn't verify". No wrong number was shown as verified. Median 2.3 seconds per check.
- **5 of 5** harassment samples got exactly the expected rules.
- With the main AI switched off, the backup answered in under 3 seconds.

The offers and expected answers were made by us, before the run on 14 Nov 2026. One miss came up in a faster run: the backup AI read "₹50 हज़ार" as ₹50. A sanity rule now turns such a reading into "couldn't verify". All rows are in [docs/TESTING.md](docs/TESTING.md).

## What to know before trusting it
- **Not tested with real borrowers yet.** All test offers and threats are made up; RBI's lists are the real public files.
- **"Not found in RBI's directory" does not mean illegal.** A cancelled registration is a dated fact, not an accusation.
- **The cost bands** (usual, costly, very costly) are our own rule of thumb, not an RBI limit.
- **Whoever has a case's 8-digit code can open it.** Photos added to a case are not blurred.
- **Bengali and Marathi** sentences are drafts, not yet approved by a native speaker.
- **Free AI plans may learn from what they are sent.** Please don't send real personal documents.

## Run it yourself
Setup is in [docs/START_HERE.md](docs/START_HERE.md); fixes are in [docs/RUNBOOK.md](docs/RUNBOOK.md).

| Folder | What is inside |
|---|---|
| `api/` | The backend (FastAPI). All logic is in `api/core/`. Postgres on Neon when hosted, SQLite locally |
| `bot/` | The Telegram bot |
| `web/` | The website and the phone app (React, Vite, Tailwind, shadcn/ui) |
| `scripts/` | Setup, run and data scripts |
| `docs/` | Decisions, architecture, testing, demo script, runbook |

## Team
Team Y2K Devs. What each person built, from the git history up to v2.0.0:

| Person | Built | Commits | Merged PRs |
|---|---|---|---|
| **Gurpreet Singh** ([@Guru2907](https://github.com/Guru2907)), lead | Project setup and CI, the photo and text reading pipeline with AI fallback, the API, database and photo cache, RBI name matching, the tamper-proof case record, the public website, the app's case pages, hosting. All of v2: Postgres, case codes, evidence photos, usage limits, phone-only app, Telegram demo | 77 | 52 |
| **Siddeshwar Jadhav** ([@siddxwar04](https://github.com/siddxwar04)) | The rupee maths and verdict rules, the Hindi, Bengali and Marathi voice, voice notes, the harassment rules, the evidence PDF, the first Telegram bot, the demo pack and its test run | 35 | 21 |
| **Tejaswini Raje** ([@tejaswinirajee](https://github.com/tejaswinirajee)) | The helper app's start: the rupee card, the check page, phone layout, install support | 9 | 2 |
| **Anam Areeba** ([@anam-areeba](https://github.com/anam-areeba)) | The RBI lender lists turned into usable data, and the first test offers | 5 | 2 |

Counts leave out merge commits and stop just before the v2.0.0 release PR.

## Built with
Telegram Bot API, Groq (Qwen, gpt-oss-20b, Whisper), Google Gemini API, edge-tts, FastAPI, Pydantic, RapidFuzz, ReportLab, Pillow, psycopg, python-telegram-bot, React, Vite, Tailwind CSS, shadcn/ui, lucide-react, motion. Hosting: Vercel, Render, Neon. AI coding tools: Claude Code, Cursor.

## Versions
- **[v2.0.0](CHANGELOG.md)** (27 Dec 2026): the version described here.
- **[colossus-submission](https://github.com/Guru2907/karzsamjho/releases/tag/colossus-submission)** (14 Nov 2026): the code exactly as it was judged at the hackathon.
