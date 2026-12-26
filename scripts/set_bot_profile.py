"""Set the Telegram bot's public profile: the "about" line, the description and the picture (D64).

This changes the LIVE bot whose TELEGRAM_BOT_TOKEN is in .env, for everyone. So it only SHOWS what it
would set, until you add --apply.

  python scripts/set_bot_profile.py            show the bot, what it has now and the new words
  python scripts/set_bot_profile.py --apply    set them

The commands menu and the bot's name are not touched. The token is never printed.
"""
import argparse
import asyncio
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image                                                # noqa: E402
from telegram import Bot, InputProfilePhotoStatic                    # noqa: E402

from api.core.config import settings                                 # noqa: E402

# On the bot's profile page and in shared links. Telegram's limit: 120 characters.
ABOUT = "Loan lene se pehle, suno. Send a loan offer, hear what it really costs. karzsamjho.vercel.app"
# In the empty chat, above the Start button. Telegram's limit: 512 characters.
DESCRIPTION = ("Loan ka offer samajh nahi aata? Uski photo ya SMS yahan bhejo, ya bolkar batao.\n"
               "Main bataunga: haath mein kitna milega, kitna lautana hoga aur kitna zyada. "
               "Hindi, Bangla ya Marathi awaaz mein.\n"
               "Koi dhamki de raha hai? Woh message forward karo, main darj kar lunga.\n\n"
               "English: send a photo of a loan offer and hear its real cost in simple words.")
PICTURE = ROOT / "docs" / "media" / "bot-picture.png"      # rupee + sound waves: the loan, spoken


def picture_jpg() -> bytes:
    """Telegram takes a JPG profile picture; ours is a PNG."""
    out = io.BytesIO()
    Image.open(PICTURE).convert("RGB").save(out, "JPEG", quality=95)
    return out.getvalue()


async def run(apply: bool) -> None:
    assert len(ABOUT) <= 120 and len(DESCRIPTION) <= 512, "too long for Telegram"
    async with Bot(settings.telegram_bot_token) as bot:
        print(f"Bot: @{bot.username}")
        print(f"\nAbout now: {(await bot.get_my_short_description()).short_description or '(empty)'}")
        print(f"About new ({len(ABOUT)}/120): {ABOUT}")
        print(f"\nDescription now: {(await bot.get_my_description()).description or '(empty)'}")
        print(f"Description new ({len(DESCRIPTION)}/512):\n{DESCRIPTION}")
        print(f"\nPicture new: {PICTURE.relative_to(ROOT).as_posix()}")
        if not apply:
            print("\nNothing was changed. Add --apply to set these on the live bot.")
            return
        await bot.set_my_short_description(ABOUT)
        await bot.set_my_description(DESCRIPTION)
        await bot.set_my_profile_photo(InputProfilePhotoStatic(picture_jpg()))
        print("\nDone: about, description and picture are set.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--apply", action="store_true", help="change the live bot")
    args = parser.parse_args()
    if not settings.telegram_bot_token:
        sys.exit("TELEGRAM_BOT_TOKEN is not set in .env")
    asyncio.run(run(args.apply))
