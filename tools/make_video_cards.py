"""Generate static intro/outro cards for the P0/P1 demo video (Pillow only)."""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "captures" / "cards"
OUT.mkdir(parents=True, exist_ok=True)
W, H = 1440, 900

F = {
    "display": "C:/Windows/Fonts/bahnschrift.ttf",
    "semi": "C:/Windows/Fonts/seguisb.ttf",
    "ui": "C:/Windows/Fonts/segoeui.ttf",
    "mono": "C:/Windows/Fonts/consola.ttf",
}


def font(kind, size):
    try:
        return ImageFont.truetype(F[kind], size)
    except Exception:
        return ImageFont.load_default()


def bg():
    img = Image.new("RGB", (W, H), (7, 10, 14))
    px = img.load()
    for y in range(H):
        for x in range(W):
            v = 0.5 + 0.5 * math.exp(-((x - 980) ** 2 / (2 * 520 ** 2) + (y - 210) ** 2 / (2 * 330 ** 2)))
            cold = math.exp(-((x - 180) ** 2 / (2 * 420 ** 2) + (y - 760) ** 2 / (2 * 260 ** 2)))
            px[x, y] = (int(7 + 13 * v + 3 * cold), int(10 + 14 * v + 8 * cold), int(14 + 17 * v + 12 * cold))
    d = ImageDraw.Draw(img, "RGBA")
    # fine dot grid
    for gy in range(40, H, 36):
        for gx in range(44, W, 36):
            d.point((gx, gy), fill=(140, 160, 180, 26))
    # large technical arcs
    for r, alpha, off in [(360, 26, (1050, 320)), (286, 36, (1050, 320)), (214, 22, (1050, 320)), (430, 16, (240, 740))]:
        cx, cy = off
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(160, 185, 200, alpha), width=1)
    for a in range(0, 360, 15):
        rad = math.radians(a)
        x0, y0 = 1050 + 286 * math.cos(rad), 320 + 286 * math.sin(0.5 * rad) * 0.9
        x1, y1 = 1050 + 296 * math.cos(rad), 320 + 296 * math.sin(0.5 * rad) * 0.9
        d.line((x0, y0, x1, y1), fill=(255, 168, 92, 80), width=1)
    return img


def brand(d, x=92, y=78, scale=1.0):
    r = int(26 * scale)
    cx, cy = x + r, y + r
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(140, 160, 180, 120), width=2)
    d.ellipse([cx - int(r * 0.62), cy - int(r * 0.62), cx + int(r * 0.62), cy + int(r * 0.62)], outline=(255, 168, 92, 235), width=2)
    d.ellipse([cx + int(r * 0.42) - 4, cy - int(r * 0.45) - 4, cx + int(r * 0.42) + 4, cy - int(r * 0.45) + 4], fill=(106, 220, 230))
    d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(255, 168, 92))
    d.text((x + 2 * r + 22, y - 4), "BIONIC HAND LAB", font=font("semi", int(22 * scale)), fill=(238, 242, 246))


def intro():
    img = bg()
    d = ImageDraw.Draw(img, "RGBA")
    brand(d)
    d.text((92, 246), "PRECISION", font=font("display", 116), fill=(244, 246, 249))
    d.text((92, 356), "DEXTEROUS", font=font("display", 116), fill=(244, 246, 249))
    d.text((94, 470), "GEAR ASSEMBLY", font=font("display", 116), fill=(255, 176, 104))
    d.line((96, 622, 660, 622), fill=(255, 168, 92, 190), width=2)
    d.text((96, 650), "P0 / P1 MILESTONE  ·  PHYSICS-RECORDED LAB DEMO", font=font("mono", 22), fill=(166, 190, 202))
    d.text((96, 706), "Gear transmission verification  ·  CRAFT five-finger contact grasp & arbor-guided lift",
           font=font("ui", 23), fill=(198, 210, 220))
    d.text((96, 752), "Full V1.1 hand-only assembly: not achieved (FAIL). This film does not claim it.",
           font=font("semi", 21), fill=(255, 190, 140))
    d.text((96, 826), "MuJoCo 3.8.1  ·  Three.js  ·  60 Hz recorded states  ·  52 automated tests", font=font("mono", 18), fill=(132, 150, 165))
    # right side technical dial
    cx, cy = 1232, 566
    for r, col, w in [(200, (150, 175, 190, 70), 1), (168, (255, 168, 92, 190), 2), (128, (150, 175, 190, 100), 1), (78, (106, 220, 230, 180), 2)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=w)
    for k in range(17):
        a = math.radians(k * 360 / 17)
        x0, y0 = cx + 144 * math.cos(a), cy + 144 * math.sin(a)
        x1, y1 = cx + 168 * math.cos(a), cy + 168 * math.sin(a)
        d.line((x0, y0, x1, y1), fill=(255, 190, 130, 200), width=3)
    for k in range(31):
        a = math.radians(k * 360 / 31 + 9)
        x0, y0 = cx + 180 * math.cos(a), cy + 180 * math.sin(a)
        x1, y1 = cx + 200 * math.cos(a), cy + 200 * math.sin(a)
        d.line((x0, y0, x1, y1), fill=(166, 190, 202, 150), width=2)
    d.text((cx - 72, cy - 12), "17 : 31", font=font("mono", 34), fill=(242, 232, 222))
    d.text((cx - 72, cy + 30), "m=2  α=20°", font=font("mono", 18), fill=(150, 170, 184))
    img.save(OUT / "intro.png")


def outro():
    img = bg()
    d = ImageDraw.Draw(img, "RGBA")
    brand(d)
    d.text((92, 210), "EVIDENCE,", font=font("display", 88), fill=(244, 246, 249))
    d.text((92, 300), "NOT ANIMATION.", font=font("display", 88), fill=(255, 176, 104))
    d.line((96, 432, 680, 432), fill=(255, 168, 92, 160), width=2)

    rows = [
        ("TRANSMISSION", "−0.548389 vs −0.548387", "0.0003 % ratio error · opposite rotation · 0 warnings @ 1 ms"),
        ("HAND TEST", "8.55 mm peak · 6.91 mm hold mean", "arbor-guided lift, 100 % hold contact · pin still engaged"),
        ("SCOPE", "V1.1 full hand-only assembly: FAIL", "no free lift, transport, insertion, second gear, lock or hand-driven mesh"),
        ("REPRODUCE", "52 tests · deterministic runs", "scripts/run_all.ps1  →  http://127.0.0.1:8765"),
    ]
    y = 476
    for k, v, sub in rows:
        d.text((96, y + 3), k, font=font("mono", 17), fill=(255, 168, 92))
        d.text((284, y - 8), v, font=font("semi", 29), fill=(238, 242, 246))
        d.text((284, y + 30), sub, font=font("ui", 18), fill=(160, 178, 192))
        y += 88
    d.text((96, 846), "CRAFT Hand (MIT, © 2026 Leo Lin) · Poly Haven (CC0) · parametric gears in-house · MuJoCo 3.8.1 · Apache-2.0 code / CC BY 4.0 docs",
           font=font("mono", 14), fill=(126, 144, 158))
    img.save(OUT / "outro.png")


if __name__ == "__main__":
    intro()
    outro()
    print("wrote", OUT)
