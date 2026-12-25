"""Generate static intro/outro cards for the P2 single-gear insertion demo video."""
from __future__ import annotations

from pathlib import Path

from PIL import ImageDraw

from make_video_cards import bg, brand, font

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "captures" / "cards_p2"
OUT.mkdir(parents=True, exist_ok=True)
W, H = 1440, 900


def intro():
    img = bg()
    d = ImageDraw.Draw(img, "RGBA")
    brand(d)
    d.text((92, 214), "ALIGN.", font=font("display", 116), fill=(244, 246, 249))
    d.text((92, 322), "INSERT.", font=font("display", 116), fill=(244, 246, 249))
    d.text((94, 438), "RELEASE.", font=font("display", 116), fill=(255, 176, 104))
    d.line((96, 590, 700, 590), fill=(255, 168, 92, 190), width=2)
    d.text((96, 614), "P2  ·  SINGLE-GEAR SHAFT INSERTION  ·  PHYSICS-RECORDED LAB DEMO",
           font=font("mono", 20), fill=(166, 190, 202))
    d.text((96, 666), "Flat free lift  →  transport over shaft A  →  contact-free stage  →  hand lowers 9 mm  →  release",
           font=font("ui", 22), fill=(198, 210, 220))
    d.text((96, 714), "Second gear (P3), 48 mm two-shaft assembly, phase/lock and hand-driven meshing (P4) are NOT achieved.",
           font=font("semi", 21), fill=(255, 190, 140))
    d.text((96, 750), "Full V1.1 remains FAIL.  P2 covers one 17T gear on shaft A only.",
           font=font("ui", 18), fill=(166, 182, 196))
    d.text((96, 832), "MuJoCo 3.8.1  ·  Three.js  ·  60 Hz recorded states  ·  20/20 formal  ·  5/5 fault cases  ·  66 tests",
           font=font("mono", 17), fill=(132, 150, 165))
    # right schematic: shaft / bore / seat with downward arrow
    cx, cy = 1160, 430
    d.text((cx - 138, cy - 180), "HAND-DRIVEN LOWERING", font=font("mono", 18), fill=(255, 168, 92))
    d.ellipse([cx - 92, cy - 150, cx + 92, cy + 34], outline=(230, 180, 120, 230), width=3)
    d.ellipse([cx - 30, cy - 90, cx + 30, cy - 30], outline=(106, 220, 230, 230), width=2)
    d.rectangle([cx - 8, cy - 30, cx + 8, cy + 132], fill=(166, 186, 200, 220))
    d.polygon([(cx, cy + 24), (cx - 10, cy + 2), (cx + 10, cy + 2)], fill=(106, 220, 230, 240))
    d.line((cx, cy - 48, cx, cy + 102), fill=(106, 220, 230, 220), width=3)
    d.rectangle([cx - 82, cy + 132, cx + 82, cy + 148], fill=(110, 120, 130, 220))
    d.text((cx + 104, cy - 102), "Ø5.0 mm tip", font=font("mono", 16), fill=(242, 232, 222))
    d.text((cx + 104, cy - 32), "Ø5.2 mm bore", font=font("mono", 16), fill=(242, 232, 222))
    d.text((cx + 104, cy + 88), "seat z = 20 mm", font=font("mono", 16), fill=(242, 232, 222))
    d.text((cx - 156, cy + 184), "0.1 mm radial clearance", font=font("mono", 16), fill=(166, 190, 202))
    d.text((cx - 156, cy + 212), "8.5 mm engagement", font=font("mono", 16), fill=(166, 190, 202))
    d.text((cx - 156, cy + 240), "offA 0.07 mm  ·  tilt 0.00°", font=font("mono", 16), fill=(166, 190, 202))
    d.text((cx - 184, cy + 286), "P2 PASS  ·  P3/P4 NOT ACHIEVED  ·  PARTIAL", font=font("semi", 17), fill=(255, 190, 140))
    img.save(OUT / "intro.png")


def outro():
    img = bg()
    d = ImageDraw.Draw(img, "RGBA")
    brand(d)
    d.text((92, 196), "ALIGNED.", font=font("display", 84), fill=(244, 246, 249))
    d.text((92, 280), "SEATED. RELEASED.", font=font("display", 84), fill=(255, 176, 104))
    d.line((96, 404, 680, 404), fill=(255, 168, 92, 160), width=2)
    rows = [
        ("FLAT LIFT / TRANSPORT", "11.59 mm peak  ·  target offA 0.06 mm  ·  tilt 7.95°", "flat grasp off the retracted-pin nest  ·  index-guided free transport  ·  0 fixture contacts"),
        ("STAGE / ALIGNMENT", "30 mm deploy  ·  0 gear-contact frames  ·  0.22 mm displacement", "Ø5.0 mm tapered shaft in Ø5.2 mm bore  ·  0.1 mm radial clearance  ·  stage parked 30 mm away"),
        ("INSERTION / SEATING", "8.50 mm engagement  ·  hand lowers 9 mm", "final offA 0.07 mm  ·  axis tilt 0.00°  ·  hand clear 100 %  ·  120 seat contacts  ·  drift 0.000 mm / 1.5 s"),
        ("EVIDENCE", "20/20 formal  ·  5/5 faults detected", "all faults SAFE_ABORT, no false success  ·  P2 PASS  ·  full V1.1 still FAIL (P3/P4 not achieved)"),
    ]
    y = 444
    for k, v, sub in rows:
        d.text((96, y + 3), k, font=font("mono", 16), fill=(255, 168, 92))
        d.text((330, y - 8), v, font=font("semi", 27), fill=(238, 242, 246))
        d.text((330, y + 30), sub, font=font("ui", 16), fill=(160, 178, 192))
        y += 88
    d.text((96, 820), "NOT CLAIMED: second 31T gear, 48 mm two-shaft assembly, phase alignment, lock, hand-driven meshing, hardware validation.",
           font=font("semi", 18), fill=(255, 190, 140))
    d.text((96, 850), "CRAFT Hand (MIT, © 2026 Leo Lin) · Poly Haven (CC0) · parametric gears/workcell by Lei Meng · MuJoCo 3.8.1 · 66 tests",
           font=font("mono", 14), fill=(126, 144, 158))
    img.save(OUT / "outro.png")


if __name__ == "__main__":
    intro()
    outro()
    print("wrote", OUT)
