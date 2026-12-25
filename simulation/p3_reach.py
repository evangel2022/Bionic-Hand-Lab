"""P3.0 reach/geometry feasibility analysis for the second (31T) gear at 48 mm.

This is a KINEMATIC workspace probe, not an implementation or proof of P3.
It uses previously sampled pad centres (tools/p20_workspace.py, 6000 random hand
configurations) to ask whether the fixed CRAFT hand can even surround a 31T gear
(tip radius 33 mm) at candidate shaft-B centres exactly 48 mm from shaft A.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone, timedelta
from pathlib import Path

import numpy as np

from . import scene as S

ROOT = S.ROOT
TZ = timezone(timedelta(hours=8))
PADS = ROOT / "experiments" / "p3_workspace_pads.npy"
OUT = ROOT / "experiments" / "p3_reach_analysis.json"


def coverage(rel: np.ndarray) -> tuple[int, float]:
    """rel = pad positions relative to a gear centre. Contact annulus for 31T."""
    dist = np.linalg.norm(rel, axis=2)
    contact = (dist >= 0.038) & (dist <= 0.046) & (np.abs(rel[:, :, 2]) <= 0.008)
    cnt = contact.sum(axis=1)
    good = np.where(cnt >= 3)[0]
    best_c = 0.0
    for i in good:
        idx = np.where(contact[i])[0]
        ang = np.sort(np.arctan2(rel[i, idx, 1], rel[i, idx, 0]))
        gaps = np.diff(np.r_[ang, ang[0] + 2 * np.pi])
        best_c = max(best_c, 1.0 - gaps.max() / (2 * np.pi))
    return int(cnt.max() if len(cnt) else 0), float(best_c)


def main() -> dict:
    if not PADS.exists():
        raise SystemExit("missing experiments/p3_workspace_pads.npy; run tools/p20_workspace.py first")
    pads = np.load(PADS)
    A = np.array(S.P2_SHAFT_XY)
    Bs = []
    for deg in range(0, 360, 10):
        a = math.radians(deg)
        bs = A + 0.048 * np.array([math.cos(a), math.sin(a)])
        zs = []
        for zc in (0.030, 0.036, 0.042):
            rel = pads - np.array([bs[0], bs[1], zc])
            cnt, cov = coverage(rel)
            zs.append({"z_mm": round(zc * 1000, 1), "max_pad_contacts": cnt, "coverage": round(cov, 3),
                       "surround_ok": bool(cnt >= 3 and cov > 0.55)})
        anyok = any(z["surround_ok"] for z in zs)
        Bs.append({"angle_deg": deg, "xy_mm": [round(float(bs[0]) * 1000, 2), round(float(bs[1]) * 1000, 2)],
                   "in_hand_xy_region": bool(-0.02 <= bs[0] <= 0.064 and 0.04 <= bs[1] <= 0.12),
                   "surround_possible": anyok, "samples": zs})
    feasible = [b for b in Bs if b["surround_possible"] and b["in_hand_xy_region"]]
    doc = {
        "schema": "bhl.p3_reach_analysis.v1",
        "created_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "status": "ANALYSIS_ONLY_NOT_IMPLEMENTED",
        "question": "Can the fixed CRAFT hand surround the 31T gear at a second shaft B exactly 48 mm from shaft A, and is a second loading nest/pin + flat transport feasible?",
        "inputs": {
            "workspace_pads_file": "experiments/p3_workspace_pads.npy",
            "workspace_samples": int(pads.shape[0]),
            "method": "random hand configurations (tools/p20_workspace.py); pad centres; no IK, no contact/force validation",
            "shaft_A_xy_mm": [round(float(v) * 1000, 2) for v in A],
            "B_candidates": "48.000 mm circle around A, every 10 deg",
            "gear_31T": {"teeth": 31, "tip_radius_mm": 33.0, "tip_diameter_mm": 66.0, "bore_diameter_mm": 6.2,
                         "hub_outer_diameter_mm": 19.0, "hub_height_mm": 14.0, "mass_kg": 0.0456},
            "gear_17T": {"teeth": 17, "tip_radius_mm": 19.0, "mass_kg": 0.0202},
            "grasp_annulus_mm": [38.0, 46.0], "min_pads": 3, "min_angular_coverage": 0.55,
        },
        "summary": {
            "candidate_B_count": len(Bs),
            "candidate_B_with_3pad_surround_inside_hand_region": len(feasible),
            "feasible_B": [{"xy_mm": b["xy_mm"], "angle_deg": b["angle_deg"],
                            "best": max(b["samples"], key=lambda s: s["coverage"])} for b in feasible],
            "verdict": "NOT ACHIEVED",
            "interpretation": (
                "A coarse kinematic probe finds a few 31T surround postures only near the right/front edge of the hand workspace "
                "(e.g. around x~58 mm, y~68 mm). This is NOT a validated grasp, lift or insert. A P3.1 experimental scene "
                "(elevated second nest/pin2, 31T free body, shaft B at 48 mm, stage B) and dynamic rim/hub grasp screens were "
                "added later, but no robust 31T grasp/lift, transport, insertion, phase alignment or 48 mm two-shaft assembly "
                "was validated. P3 remains NOT ACHIEVED; see experiments/p3_scene_attempts.json."
                if feasible else
                "No candidate B on the 48 mm circle is simultaneously inside the sampled hand region and surroundable by 3+ pads for the 31T gear in this coarse probe. "
                "A P3.1 experimental scene and rim/hub grasp screens were added later (experiments/p3_scene_attempts.json) but "
                "no robust 31T grasp/lift, transport, insertion, phase alignment or 48 mm assembly was validated. P3 remains NOT ACHIEVED."
            ),
            "why_not_reused": [
                "P2 flat transport is tuned to the 17T gear and lands only ~10 mm from its source nest; it was not validated for the 31T (Ø66 mm, 45.6 g, 2.26x mass, 1.74x tip radius).",
                "A second shaft 48 mm from A lies outside the P2 transport region; the 31T gear also needs a Ø6.2 mm bore / larger pin / larger nest.",
                "31T surround postures, if any, differ from the P2 thumb-back pinch; grasp, lift, transport, and phase alignment would all need independent validation and 20-trial/fault studies.",
                "Phase alignment (17T/31T tooth phase at 48 mm) and locking are not implemented.",
            ],
        },
        "candidates": Bs,
        "not_claimed": ["P3 implementation", "second gear assembly", "phase alignment", "locking", "P4 hand-driven meshing", "20/20 full V1.1", "full V1.1 video"],
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print("feasible B:", [(b["xy_mm"], b["angle_deg"]) for b in feasible])
    print("verdict:", doc["summary"]["verdict"])
    return doc


if __name__ == "__main__":
    main()
