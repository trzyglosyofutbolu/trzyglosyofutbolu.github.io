"""Obrazki do podglądu linków (karty na X i w komunikatorach), 1200x630.

Wymaga biblioteki Pillow. Gdy jej brak, build.py pomija obrazki pozycji
i podgląd używa ogólnego obrazka strony (og.png).
"""
import pathlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = pathlib.Path(__file__).parent
FONTS = ROOT / "fonts"
W, H = 1200, 630
BG = (11, 18, 15)
INK = (238, 242, 236)
MUTED = (142, 155, 147)
ACCENT = (212, 240, 90)
COLORS = {"stec": (127, 160, 242), "zachodny": (92, 203, 146), "zelazny": (234, 170, 82)}
FULL = {"stec": "Rafał Stec", "zachodny": "Michał Zachodny", "zelazny": "Piotr Żelazny"}
SHORT = {"stec": "Stec", "zachodny": "Zachodny", "zelazny": "Żelazny"}


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def base_canvas(glow):
    img = Image.new("RGB", (W, H), BG)
    layer = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(layer)
    for (cx, cy, r, col) in glow:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=tuple(int(BG[i] + (col[i] - BG[i]) * 0.22) for i in range(3)))
    layer = layer.filter(ImageFilter.GaussianBlur(120))
    img.paste(layer)
    d = ImageDraw.Draw(img)
    # linie boiska w tle
    line = (28, 40, 33)
    d.ellipse((W - 330, H - 230, W + 130, H + 230), outline=line, width=3)
    d.line((W - 100, 0, W - 100, H), fill=line, width=3)
    return img, d


def kicker(d, x, y):
    d.ellipse((x, y - 7, x + 14, y + 7), fill=ACCENT)
    d.text((x + 26, y), "TRZY GŁOSY O FUTBOLU", font=font("IBMPlexMono-Medium.ttf", 26), fill=ACCENT, anchor="lm")


def wrap(d, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def item_card(r, path):
    keys = r["keys"] or ["stec"]
    cols = [COLORS[k] for k in keys]
    img, d = base_canvas([(120 + i * 380, 80, 340, c) for i, c in enumerate(cols)])
    x = 80
    # pasek w kolorach autorów
    seg = (H - 120) / len(cols)
    for i, c in enumerate(cols):
        d.rectangle((0, 60 + i * seg, 14, 60 + (i + 1) * seg), fill=c)
    kicker(d, x, 80)
    # autorzy
    names = [FULL[k] for k in keys] if len(keys) == 1 else [SHORT[k] for k in keys]
    if "(gość)" in r["authors"] and len(keys) == 1:
        names = [names[0] + " (gość)"]
    fa = font("BarlowCondensed-Bold.ttf", 46)
    ax, ay = x, 158
    for i, (k, n) in enumerate(zip(keys, names)):
        d.ellipse((ax, ay - 11, ax + 22, ay + 11), fill=COLORS[k])
        ax += 34
        d.text((ax, ay), n.upper(), font=fa, fill=COLORS[k], anchor="lm")
        ax += d.textlength(n.upper(), font=fa) + 30
    # tytuł: największy rozmiar, przy którym mieści się w polu między autorami a stopką
    top, bottom = 205, H - 118
    title = r["title"].upper()
    for size in (88, 80, 72, 66, 60, 54, 48, 44):
        ft = font("BarlowCondensed-ExtraBold.ttf", size)
        lh = int(size * 0.98)
        lines = wrap(d, title, ft, W - x - 150)
        if len(lines) * lh <= bottom - top:
            break
    maxl = max(1, (bottom - top) // lh)
    if len(lines) > maxl:
        lines = lines[:maxl]
        lines[-1] = lines[-1].rstrip(" ,.:;") + "…"
    ty = top + (bottom - top - len(lines) * lh) // 2
    for ln in lines:
        d.text((x, ty), ln, font=ft, fill=INK, anchor="la")
        ty += lh
    # stopka: rodzaj, medium, data
    fm = font("IBMPlexMono-Medium.ttf", 24)
    y, m, dd = r["date"].split("-")
    meta = f'{r["type"]} · {r["medium"]} · {int(dd)}.{m}.{y}'
    if d.textlength(meta, font=fm) > W - x - 150:
        while d.textlength(meta + "…", font=fm) > W - x - 150 and len(meta) > 20:
            meta = meta[:-1]
        meta = meta.rstrip(" ·") + "…"
    d.text((x, H - 72), meta, font=fm, fill=MUTED, anchor="lm")
    img.save(path, optimize=True)


def site_card(path):
    img, d = base_canvas([(140, 90, 360, COLORS["stec"]), (600, 60, 360, COLORS["zachodny"]), (1060, 90, 360, COLORS["zelazny"])])
    x = 80
    kicker(d, x, 88)
    fh = font("BarlowCondensed-ExtraBold.ttf", 150)
    d.text((x, 140), "TRZY GŁOSY", font=fh, fill=INK)
    d.text((x, 280), "O FUTBOLU", font=fh, fill=ACCENT)
    fa = font("BarlowCondensed-Bold.ttf", 46)
    ax = x
    for k in ("stec", "zachodny", "zelazny"):
        d.ellipse((ax, 479, ax + 22, 501), fill=COLORS[k])
        ax += 34
        n = FULL[k].upper()
        d.text((ax, 490), n, font=fa, fill=COLORS[k], anchor="lm")
        ax += d.textlength(n, font=fa) + 36
    d.text((x, H - 80), "Teksty, podcasty i wideo w jednym miejscu. Nieoficjalny agregator.", font=font("IBMPlexMono-Medium.ttf", 24), fill=MUTED)
    img.save(path, optimize=True)
