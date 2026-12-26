"""Make the plain QR that opens the Telegram bot's one-tap demo (D64): web/public/qr-telegram.png.

Plain on purpose: the portrait QR (make_qr.py) opens the helper app; the two must not look alike.
Dev tool only. Needs: pip install segno        Optional check: pip install zxing-cpp pillow

  python scripts/make_bot_qr.py [--check]
"""
import argparse
from pathlib import Path

import segno

URL = "https://t.me/karzsamjho_demo_bot?start=demo"     # the same address as web/src/lib/bot.ts
OUT = Path(__file__).resolve().parents[1] / "web" / "public" / "qr-telegram.png"

parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
parser.add_argument("--check", action="store_true", help="read the picture back like a phone")
args = parser.parse_args()

qr = segno.make(URL, error="m", micro=False)
qr.save(str(OUT), scale=20, border=4, dark="#181410", light="#faf6ee")
print("wrote", OUT.name, "version", qr.designator, "size", qr.symbol_size(scale=20, border=4))
if args.check:
    import zxingcpp
    from PIL import Image
    for size in (820, 288, 160):
        found = zxingcpp.read_barcodes(Image.open(OUT).convert("RGB").resize((size, size)))
        print(f"{size}px:", "reads OK" if [b.text for b in found] == [URL] else "FAILED")
