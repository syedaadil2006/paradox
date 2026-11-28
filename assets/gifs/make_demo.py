"""Build assets/gifs/demo.gif from REAL PARADOX output: every command below is executed on a fresh
copy of examples/buggy_shop and its captured stdout is rendered frame by frame. Needs Pillow.
python assets/gifs/make_demo.py"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
W, H, PAD, LH, MAXL = 1000, 560, 22, 20, 22
COL = {"bg": "#080D18", "bar": "#111827", "txt": "#E2E8F0", "mut": "#94A3B8", "cyan": "#22D3EE",
       "HIGH": "#EF4444", "CRIT": "#EF4444", "MEDI": "#F59E0B", "LOW ": "#94A3B8", "INFO": "#94A3B8", "ok": "#22C55E"}
SCENES = [
    ("RealityCheck: what is fake in this AI-generated app?", ["reality"]),
    ("FeatureAfterlife: can we safely delete 'subscriptions' later?", ["afterlife", "--feature", "subscriptions", "--execute"]),
    ("TokenZero: second run is served from cache", ["reality"]),
]


def mono(size):
    for f in ("C:/Windows/Fonts/consola.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "/System/Library/Fonts/Menlo.ttc"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


F, FS = mono(15), mono(12)


def frame(title, lines):
    im = Image.new("RGB", (W, H), COL["bg"])
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 34], fill=COL["bar"])
    for i, c in enumerate(("#EF4444", "#F59E0B", "#22C55E")):
        d.ellipse([16 + i * 20, 12, 28 + i * 20, 24], fill=c)
    d.text((90, 10), title, font=F, fill=COL["cyan"])
    y = 34 + PAD
    for ln in lines[-MAXL:]:
        tag = ln.strip()[:4]
        col = COL["cyan"] if ln.startswith("$") else COL.get(tag, COL["ok"] if "VERIFIED" in ln else COL["txt"])
        d.text((PAD, y), ln[:112], font=F, fill=col)
        y += LH
    d.text((PAD, H - 22), "Real output captured from `python scripts/paradox.py` on examples/buggy_shop · github.com/syedaadil2006/paradox",
           font=FS, fill=COL["mut"])
    return im.convert("P", palette=Image.ADAPTIVE, colors=32)


def main():
    tmp = Path(tempfile.mkdtemp(prefix="pdx-gif-"))
    proj = tmp / "buggy_shop"
    shutil.copytree(ROOT / "examples/buggy_shop", proj, ignore=shutil.ignore_patterns(".paradox", "__pycache__"))
    frames, durs = [], []
    try:
        for title, args in SCENES:
            cmd = f"$ paradox {' '.join(args)}"
            for i in range(0, len(cmd) + 1, 3):  # typing effect
                frames.append(frame(title, [cmd[:i] + "▌"]))
                durs.append(40)
            out = subprocess.run([sys.executable, str(ROOT / "scripts/paradox.py"), *args, "--project", str(proj)],
                                 capture_output=True, text=True, encoding="utf-8", check=True).stdout.splitlines()
            shown = [cmd]
            for ln in out:
                shown.append(ln.replace(str(proj), "buggy_shop"))
                frames.append(frame(title, shown))
                durs.append(110)
            durs[-1] = 2600
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    out = ROOT / "assets/gifs/demo.gif"
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durs, loop=0, optimize=True)
    print(f"{out} ({len(frames)} frames, {out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
