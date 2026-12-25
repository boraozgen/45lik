#!/usr/bin/env python3
"""Soundcheck – DIY music-timeline cards (personal use).

Reads sarkilar.csv and writes kartlar.pdf: A4 pages, 12 cards per page,
fronts (QR) and backs (year/artist/title) on alternating pages, laid out
for double-sided printing ("flip on long edge").

Each QR code holds only your site's address plus the card number
(BASE_URL + "?tr0015"). The site looks it up in cards/<edition>.json and
opens the song, so the QR reveals nothing and links can be changed later
without reprinting.

If the 'link' column is empty, the song opens as a Spotify search.
Paste an exact Spotify/YouTube link there to play precisely that track,
rerun this script, then commit and push cards/<edition>.json.
"""
import csv, io, json, sys, urllib.parse
from pathlib import Path
import qrcode
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

# Where the site is hosted.
# Must be set before printing: it is baked into every QR code.
BASE_URL = "https://soundcheck.ozgen.me/"

# Printed on every card. A new edition gets its own code, CSV and cards/<code>.json.
GAME = "SOUNDCHECK"
EDITION = "Türkçe"
EDITION_CODE = "tr"
VERSION = "1.0"

HERE = Path(__file__).parent
FONT_DIR = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("Sans", FONT_DIR + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("SansBold", FONT_DIR + "DejaVuSans-Bold.ttf"))

CARD = 6.5 * cm
COLS, ROWS = 3, 4
PER_PAGE = COLS * ROWS
PW, PH = A4
MX = (PW - COLS * CARD) / 2
MY = (PH - ROWS * CARD) / 2

# One colour per decade (back side)
DECADE_COLORS = {
    1960: "#6d4c41", 1970: "#e65100", 1980: "#ad1457", 1990: "#6a1b9a",
    2000: "#1565c0", 2010: "#00838f", 2020: "#2e7d32",
}


def link_for(row):
    if row.get("link", "").strip():
        return row["link"].strip()
    q = urllib.parse.quote(f'{row["sanatci"]} {row["sarki"]}')
    return f"https://open.spotify.com/search/{q}"


def qr_data(row):
    return f"{BASE_URL}?{EDITION_CODE}{row['no']}" if BASE_URL else link_for(row)


def qr_image(data):
    img = qrcode.make(data, border=1, box_size=10)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return ImageReader(buf)


def fit_text(c, text, font, max_size, max_width):
    size = max_size
    while size > 6 and c.stringWidth(text, font, size) > max_width:
        size -= 0.5
    return size


def wrap(c, text, font, size, max_width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if c.stringWidth(t, font, size) <= max_width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def cell_xy(i, mirror=False):
    col, row = i % COLS, i // COLS
    if mirror:  # long-edge duplex flips columns
        col = COLS - 1 - col
    return MX + col * CARD, PH - MY - (row + 1) * CARD


def draw_cut_lines(c):
    c.setStrokeColor("#bbbbbb")
    c.setLineWidth(0.3)
    for k in range(COLS + 1):
        x = MX + k * CARD
        c.line(x, MY, x, PH - MY)
    for k in range(ROWS + 1):
        y = MY + k * CARD
        c.line(MX, y, PW - MX, y)


def draw_front(c, x, y, row):
    c.setFillColor("#111111")
    c.rect(x, y, CARD, CARD, stroke=0, fill=1)
    qs = CARD * 0.66
    c.setFillColor("white")
    c.roundRect(x + (CARD - qs) / 2 - 4, y + CARD * 0.22 - 4, qs + 8, qs + 8, 6, stroke=0, fill=1)
    c.drawImage(qr_image(qr_data(row)), x + (CARD - qs) / 2, y + CARD * 0.22, qs, qs)
    c.setFont("SansBold", 11)
    c.setFillColor("#ffcc00")
    c.drawCentredString(x + CARD / 2, y + CARD * 0.10, GAME)
    c.setFont("Sans", 5.5)
    c.setFillColor("#999999")
    c.drawCentredString(x + CARD / 2, y + CARD * 0.045, f"{EDITION.upper()}  ·  v{VERSION}")


def draw_back(c, x, y, row):
    year = int(row["yil"])
    color = DECADE_COLORS.get(year // 10 * 10, "#444444")
    c.setFillColor(color)
    c.rect(x, y, CARD, CARD, stroke=0, fill=1)
    c.setFillColor("white")
    pad = 0.4 * cm
    w = CARD - 2 * pad
    # artist (top)
    size = 11
    lines = wrap(c, row["sanatci"], "SansBold", size, w)[:2]
    ty = y + CARD - pad - size
    c.setFont("SansBold", size)
    for ln in lines:
        c.drawCentredString(x + CARD / 2, ty, ln)
        ty -= size + 2
    # year (middle)
    c.setFont("SansBold", 44)
    c.drawCentredString(x + CARD / 2, y + CARD / 2 - 15, str(year))
    # title (bottom, italic-ish via regular font)
    size = 11
    lines = wrap(c, row["sarki"], "Sans", size, w)[:2]
    ty = y + pad + (len(lines) - 1) * (size + 2)
    c.setFont("Sans", size)
    for ln in lines:
        c.drawCentredString(x + CARD / 2, ty, ln)
        ty -= size + 2
    # card number (small, bottom right)
    c.setFont("Sans", 6)
    c.setFillColor("#ffffff")
    c.drawRightString(x + CARD - 4, y + 4, f"{EDITION_CODE.upper()}-{row['no']}")


def main():
    csv_path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "sarkilar.csv"
    out = HERE / f"soundcheck-{EDITION_CODE}-v{VERSION}.pdf"
    with open(csv_path, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r.get("yil", "").strip()]
    c = canvas.Canvas(str(out), pagesize=A4)
    c.setTitle(f"Soundcheck – {EDITION} v{VERSION}")
    for start in range(0, len(rows), PER_PAGE):
        chunk = rows[start:start + PER_PAGE]
        for i, r in enumerate(chunk):
            draw_front(c, *cell_xy(i), r)
        draw_cut_lines(c)
        c.showPage()
        for i, r in enumerate(chunk):
            draw_back(c, *cell_xy(i, mirror=True), r)
        draw_cut_lines(c)
        c.showPage()
    c.save()
    print(f"{len(rows)} kart -> {out}")

    nos = [r["no"] for r in rows]
    if len(set(nos)) != len(nos):
        sys.exit("HATA: 'no' sütununda tekrar eden numara var.")
    site_json = HERE.parent / "cards" / f"{EDITION_CODE}.json"
    site_json.parent.mkdir(exist_ok=True)
    site_json.write_text(json.dumps({r["no"]: link_for(r) for r in rows}, indent=1), encoding="utf-8")
    print(f"site lookup -> {site_json}")
    if not BASE_URL:
        print("UYARI: BASE_URL boş – QR kodları hâlâ doğrudan Spotify'a gidiyor. Yazdırmadan önce ayarla.")


if __name__ == "__main__":
    main()
