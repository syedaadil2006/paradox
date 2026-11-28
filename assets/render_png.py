"""Render PNG versions of the PARADOX brand assets (mirrors the SVGs). Needs Pillow:
python assets/render_png.py"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

A = Path(__file__).parent
BG, BG2, CYAN, VIOLET, TXT, MUT, GRID = "#080D18", "#111827", "#22D3EE", "#8B5CF6", "#F8FAFC", "#94A3B8", "#1E293B"
S = 2  # supersample for anti-aliasing


def font(names, size):
    for n in names:
        for d in ("C:/Windows/Fonts/", "/usr/share/fonts/truetype/dejavu/", "/Library/Fonts/", ""):
            try:
                return ImageFont.truetype(d + n, size * S)
            except OSError:
                pass
    return ImageFont.load_default(size * S)


BOLD = lambda s: font(["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf"], s)
REG = lambda s: font(["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf", "Arial.ttf"], s)
MONO = lambda s: font(["consola.ttf", "DejaVuSansMono.ttf", "Menlo.ttc"], s)


def icon(d, x, y, k=1.0):
    """The two-ring mark, drawn in a 122x120 box at (x, y) scaled by k."""
    w = int(7 * k * S)
    c = lambda cx, cy, r: [(x + (cx - r) * k) * S, (y + (cy - r) * k) * S, (x + (cx + r) * k) * S, (y + (cy + r) * k) * S]
    d.ellipse(c(50, 60, 30), outline=CYAN, width=w)
    d.ellipse(c(72, 60, 30), outline=VIOLET, width=w)
    d.arc(c(61 - 0, 60, 27), -90, 90, fill=TXT, width=w)
    d.ellipse(c(61, 60, 5), fill=TXT)


def canvas(w, h, grid=True):
    im = Image.new("RGB", (w * S, h * S), BG)
    d = ImageDraw.Draw(im)
    for i in range(h * S):  # vertical gradient BG -> BG2
        t = i / (h * S)
        a, b = Image.new("RGB", (1, 1), BG).getpixel((0, 0)), Image.new("RGB", (1, 1), BG2).getpixel((0, 0))
        d.line([(0, i), (w * S, i)], fill=tuple(int(a[j] + (b[j] - a[j]) * t) for j in range(3)))
    if grid:
        for gx in range(0, w * S, 40 * S):
            d.line([(gx, 0), (gx, h * S)], fill=GRID)
        for gy in range(0, h * S, 40 * S):
            d.line([(0, gy), (w * S, gy)], fill=GRID)
    return im, d


def banner(w, h, out):
    im, d = canvas(w, h)
    y = h // 2
    r = min(h // 3, 150)
    for cx, col in ((w - r - 110, CYAN), (w - r - 50, VIOLET)):
        d.ellipse([(cx - r) * S, (y - r) * S, (cx + r) * S, (y + r) * S], outline=col, width=2 * S)
    d.rounded_rectangle([70 * S, (y - 60) * S, 192 * S, (y + 60) * S], radius=26 * S, fill=BG)
    icon(d, 70, y - 60)
    d.text((210 * S, (y - 6) * S), "PARADOX", font=BOLD(64), fill=TXT, anchor="ls")
    d.text((212 * S, (y + 34) * S), "More intelligence. Fewer tokens.", font=REG(26), fill=CYAN, anchor="ls")
    d.text((212 * S, (y + 68) * S), "Agent skill for Claude Code · Cursor · Codex — local-first, evidence-backed",
           font=MONO(17), fill=MUT, anchor="ls")
    im.resize((w, h), Image.LANCZOS).save(out, optimize=True)


def icon_png(size, out):
    im = Image.new("RGBA", (122 * S, 120 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 122 * S, 120 * S], radius=26 * S, fill=BG)
    icon(d, 0, 0)
    im.resize((size, round(size * 120 / 122)), Image.LANCZOS).save(out, optimize=True)


if __name__ == "__main__":
    banner(1280, 320, A / "banners/banner.png")
    banner(1280, 640, A / "social-preview/social-preview.png")
    icon_png(512, A / "logos/icon.png")
    print("rendered PNGs")
