"""Generate static intro/outro cards for the P1.5 demo video."""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

from make_video_cards import F, bg, brand, font

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "captures" / "cards_p15"
OUT.mkdir(parents=True, exist_ok=True)
W, H = 1440, 900


def intro():
    img = bg()
    d = ImageDraw.Draw(img, "RGBA")
    brand(d)
    d.text((92, 224), "FIXTURE", font=font("display", 112), fill=(244, 246, 249))
    d.text((92, 330), "RECOVERY.", font=font("display", 112), fill=(244, 246, 249))
    d.text((94, 442), "RETRACTABLE PIN", font=font("display", 108), fill=(255, 176, 104))
    d.line((96, 580, 700, 580), fill=(255, 168, 92, 190), width=2)
    d.text((96, 604), "P1.5  ·  USER-AUTHORIZED FIXTURE CHANGE  ·  PHYSICS-RECORDED LAB DEMO",
           font=font("mono", 20), fill=(166, 190, 202))
    d.text((96, 656), "Verified thumb-back grasp  →  12 mm pin retract  →  hand-only free lift  →  free transport hold",
           font=font("ui", 22), fill=(198, 210, 220))
    d.text((96, 704), "Shaft insertion, second gear, lock and hand-driven meshing are NOT claimed.",
           font=font("semi", 21), fill=(255, 190, 140))
    d.text((96, 740), "Full V1.1 assembly remains FAIL.  P1.5 covers fixture recovery, free lift and a held transfer-zone transport.",
           font=font("ui", 18), fill=(166, 182, 196))
    d.text((96, 826), "MuJoCo 3.8.1  ·  Three.js  ·  60 Hz recorded states  ·  20/20 formal trials  ·  5/5 fault cases  ·  59 tests",
           font=font("mono", 17), fill=(132, 150, 165))

    # right side: pin / guide-bore / gear-hub schematic with retract arrow
    cx, cy = 1170, 440
    d.text((cx - 106, cy - 174), "PIN RETRACTION", font=font("mono", 18), fill=(255, 168, 92))
    d.rectangle([cx - 84, cy - 116, cx + 84, cy + 24], outline=(150, 175, 190, 120), width=1)
    d.rectangle([cx - 14, cy - 150, cx + 14, cy - 36], outline=(255, 168, 92, 230), width=2)
    d.line((cx, cy - 132, cx, cy + 52), fill=(106, 220, 230, 230), width=3)
    d.polygon([(cx, cy + 66), (cx - 10, cy + 48), (cx + 10, cy + 48)], fill=(106, 220, 230, 240))
    d.text((cx + 26, cy - 104), "28.0 mm", font=font("mono", 17), fill=(242, 232, 222))
    d.text((cx + 26, cy + 18), "16.0 mm", font=font("mono", 17), fill=(242, 232, 222))
    d.text((cx - 96, cy + 82), "12.0 mm travel", font=font("mono", 17), fill=(166, 190, 202))
    d.text((cx - 96, cy + 108), "guide bore 1.2 mm radial clearance", font=font("mono", 15), fill=(132, 150, 165))
    d.text((cx - 96, cy + 132), "max upward pin force 0.048 N", font=font("mono", 15), fill=(132, 150, 165))
    d.ellipse([cx - 210, cy + 186, cx + 210, cy + 226], outline=(255, 168, 92, 70), width=1)
    d.text((cx - 172, cy + 244), "P1.5 PASS  ·  FULL V1.1 FAIL", font=font("semi", 18), fill=(255, 190, 140))
    img.save(OUT / "intro.png")


def outro():
    img = bg()
    d = ImageDraw.Draw(img, "RGBA")
    brand(d)
    d.text((92, 196), "PIN RELEASED.", font=font("display", 84), fill=(244, 246, 249))
    d.text((92, 280), "HAND CARRIES.", font=font("display", 84), fill=(255, 176, 104))
    d.line((96, 404, 680, 404), fill=(255, 168, 92, 160), width=2)
    rows = [
        ("PIN RELEASE", "12.0 mm travel  ·  top 28 → 16 mm", "max upward pin force 0.048 N (0.24 × weight) · gear rise 0.00 mm · drops 1.36 mm"),
        ("FREE LIFT", "14.83 mm peak  ·  clearance 13.59 mm", "24/24 verify frames free of pin, nest and table · hand-only lift"),
        ("FREE TRANSFER", "13.4 mm shift  ·  target error ≤ 3.16 mm", "1.0 s hold · 100 % contact · min force 12.94 N · max speed 0.0009 m/s"),
        ("EVIDENCE", "20/20 formal  ·  5/5 faults detected", "all faults SAFE_ABORT, no false success · P1.5 PASS · full V1.1 assembly still FAIL"),
    ]
    y = 444
    for k, v, sub in rows:
        d.text((96, y + 3), k, font=font("mono", 17), fill=(255, 168, 92))
        d.text((284, y - 8), v, font=font("semi", 28), fill=(238, 242, 246))
        d.text((284, y + 30), sub, font=font("ui", 17), fill=(160, 178, 192))
        y += 88
    d.text((96, 820), "NOT CLAIMED: shaft insertion, placement/release on a shaft, second gear, lock, hand-driven meshing, hardware validation.",
           font=font("semi", 18), fill=(255, 190, 140))
    d.text((96, 850), "CRAFT Hand (MIT, © 2026 Leo Lin) · Poly Haven (CC0) · parametric gears in-house · MuJoCo 3.8.1 · 59 tests",
           font=font("mono", 14), fill=(126, 144, 158))
    img.save(OUT / "outro.png")


if __name__ == "__main__":
    intro()
    outro()
    print("wrote", OUT)
