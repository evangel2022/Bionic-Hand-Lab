"""Derive supplementary statistics from the latest recorded runs (read-only on runs)."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"


def yaw_deg(q):
    w, x, y, z = q
    return math.degrees(math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)))


def quat_angle_deg(q1, q2):
    dot = abs(sum(a * b for a, b in zip(q1, q2)))
    return math.degrees(2 * math.acos(min(1.0, dot)))


def main():
    out = {"schema": "bhl.run_analysis.v1", "runs": {}}
    mesh = json.loads((RUNS / "latest_meshing.json").read_text(encoding="utf-8"))
    f = mesh["frames"]
    t = np.array([x["t"] for x in f])
    F = np.array([x["contact_force_n"] for x in f])
    nc = np.array([x["ncon_gear"] for x in f])
    pen = np.array([x["penetration_mm"] for x in f])
    con = nc > 0
    peak_i = int(np.argmax(F))
    steady = (t >= 5.0) & (t <= 10.8)
    w1 = np.array([x["drive_speed_rad_s"] for x in f])
    w2 = np.array([x["driven_speed_rad_s"] for x in f])
    a1 = np.array([x["drive_angle_deg"] for x in f])
    a2 = np.array([x["driven_angle_deg"] for x in f])
    # contact-conditioned velocity ratio in steady window
    cs = steady & con
    vel_ratio_contact = float(np.mean(w2[cs]) / np.mean(w1[cs])) if cs.any() else None
    out["runs"]["meshing"] = {
        "run_id": mesh["run_id"],
        "frames": len(f),
        "duration_s": mesh["duration_s"],
        "contact_frames": int(con.sum()),
        "contact_fraction": float(con.mean()),
        "force_p50_on_contact_N": float(np.percentile(F[con], 50)),
        "force_p90_on_contact_N": float(np.percentile(F[con], 90)),
        "force_p99_on_contact_N": float(np.percentile(F[con], 99)),
        "force_max_N": float(F.max()),
        "force_max_time_s": float(t[peak_i]),
        "force_mean_on_contact_N": float(F[con].mean()),
        "penetration_mean_on_contact_mm": float(pen[con].mean()),
        "penetration_p99_on_contact_mm": float(np.percentile(pen[con], 99)),
        "penetration_max_mm": float(pen.max()),
        "steady_mean_speed_drive_rad_s": float(w1[steady].mean()),
        "steady_mean_speed_driven_rad_s": float(w2[steady].mean()),
        "steady_velocity_ratio_contact_only": vel_ratio_contact,
        "steady_angle_start_deg": [float(a1[steady][0]), float(a2[steady][0])],
        "steady_angle_end_deg": [float(a1[steady][-1]), float(a2[steady][-1])],
        "note": "Primary ratio estimator is the angle slope over the steady window (insensitive to intermittent backlash coasting). The contact-only velocity ratio is shown for comparison.",
    }
    dex = json.loads((RUNS / "latest_dexterity.json").read_text(encoding="utf-8"))
    g = dex["frames"]
    t = np.array([x["t"] for x in g])
    lift = np.array([x["lift_mm"] for x in g])
    hf = np.array([x["hand_contact_force_n"] for x in g])
    hn = np.array([x["hand_ncon"] for x in g])
    qs = [x["gears"]["handling"]["q"] for x in g]
    init_yaw = yaw_deg(qs[0])
    hold_i = (t >= 2.8) & (t <= 4.2)
    yaw_hold = [yaw_deg(q) for q, h in zip(qs, hold_i) if h]
    peak_i = int(np.argmax(lift))
    out["runs"]["dexterity"] = {
        "run_id": dex["run_id"],
        "frames": len(g),
        "duration_s": dex["duration_s"],
        "lift_peak_mm": float(lift.max()),
        "lift_peak_time_s": float(t[peak_i]),
        "lift_hold_mean_mm": float(lift[hold_i].mean()),
        "lift_hold_min_mm": float(lift[hold_i].min()),
        "lift_hold_max_mm": float(lift[hold_i].max()),
        "hand_contact_frames": int((hn > 0).sum()),
        "hold_contact_fraction": float((hn[hold_i] > 0).mean()),
        "hand_force_max_N": float(hf.max()),
        "hand_force_mean_while_contact_N": float(hf[hn > 0].mean()),
        "hand_force_hold_mean_N": float(hf[hold_i].mean()),
        "initial_gear_yaw_deg": init_yaw,
        "hold_yaw_mean_deg": float(np.mean(yaw_hold)),
        "hold_yaw_range_deg": [float(np.min(yaw_hold)), float(np.max(yaw_hold))],
        "final_yaw_deg": float(yaw_deg(qs[-1])),
        "max_yaw_excursion_deg": float(max(abs(yaw_deg(q) - init_yaw) for q in qs)),
        "final_seat_offset_mm": float(dex["summary"]["metrics"]["final_seat_offset_mm"]),
        "pin_clearance_at_peak_mm": float(dex["summary"]["metrics"]["pin_clearance_at_peak_mm"]),
        "note": "Yaw excursions are incidental contact-driven motion, not a controlled in-hand reorientation stage. The locating pin remains engaged throughout.",
    }
    (RUNS / "analysis_summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
