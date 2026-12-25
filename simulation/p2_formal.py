"""P2 formal 20-trial repeatability study (same parameters/controller, no tuning)."""
from __future__ import annotations

import csv
import hashlib
import json
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

from . import p2, scene as S

ROOT = S.ROOT
OUT = ROOT / "experiments"
TZ = timezone(timedelta(hours=8))
N_TRIALS = 20


def main() -> dict:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    trials = []
    for i in range(1, N_TRIALS + 1):
        rid = f"p2-formal-{i:02d}"
        tr = p2.run_p2(write=False, run_id=rid, fault=None)
        s = tr["summary"]; m = s["metrics"]
        checks_ok = all(c["status"] == "pass" for c in s["checks"])
        ok = bool(s["verdict"] == "pass" and checks_ok and m["finite"] and m["solver_warnings"] == 0)
        payload = json.dumps(tr["frames"], sort_keys=True, separators=(",", ":")).encode("utf-8")
        trials.append({
            "trial": i, "run_id": rid, "verdict": s["verdict"], "pass": ok, "checks_all_pass": checks_ok,
            "pin_travel_mm": m["pin_travel_mm"], "pin_up_force_max_n": m["pin_up_force_max_n"],
            "lift_peak_mm": m["lift_peak_mm"], "tilt_at_target_deg": m["tilt_at_target_deg"],
            "offA_at_target_mm": m["offA_at_target_mm"], "stage_travel_max_mm": m["stage_travel_max_mm"],
            "deploy_gear_displacement_mm": m["deploy_gear_displacement_mm"], "deploy_gear_contact_frames": m["deploy_gear_contact_frames"],
            "insertion_depth_max_mm": m["insertion_depth_max_mm"], "insertion_offA_mm": m["insertion_offA_mm"],
            "insertion_tilt_deg": m["insertion_tilt_deg"], "p2_force_peak_all_n": m["p2_force_peak_all_n"],
            "release_hand_clear_fraction": m["release_hand_clear_fraction"], "seat_fraction": m["seat_fraction"],
            "final_tilt_deg": m["final_tilt_deg"], "final_offA_mm": m["final_offA_mm"], "final_drift_mm": m["final_drift_mm"],
            "final_speed_m_s": m["final_speed_m_s"], "final_pos_mm": m["final_pos_mm"],
            "finite": m["finite"], "solver_warnings": m["solver_warnings"], "frames": len(tr["frames"]),
            "frames_sha256": hashlib.sha256(payload).hexdigest(),
        })
        print(f"trial {i:02d}/{N_TRIALS}: {'PASS' if ok else 'FAIL'} depth {m['insertion_depth_max_mm']:.2f} mm offA {m['final_offA_mm']:.2f} mm tilt {m['final_tilt_deg']:.2f} deg handclear {m['release_hand_clear_fraction']:.2f} hash {trials[-1]['frames_sha256'][:10]}")
    passed = sum(1 for t in trials if t["pass"])
    hashes = {t["frames_sha256"] for t in trials}
    doc = {
        "schema": "bhl.p2_formal_20.v1",
        "created_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "study": "P2 formal 20-trial repeatability — single-gear shaft insertion, seating and release",
        "protocol": "20 independent fresh MuJoCo runs; identical model, parameters, state machine, controller and timing; no tuning/skips/selection. All 20 executed sequentially.",
        "parameters": {
            "dt_ms": 1.0, "duration_s": 14.0, "pin_travel_mm": 12.0, "pin_friction_mu": 0.005,
            "shaft_A_xy_m": list(S.P2_SHAFT_XY), "shaft_radius_mm": S.P2_SHAFT_R * 1000.0,
            "shaft_top_mm": S.P2_SHAFT_TOP * 1000.0, "seat_top_mm": S.P2_SEAT_Z * 1000.0,
            "engagement_mm": (S.P2_SHAFT_TOP - S.P2_SEAT_Z) * 1000.0,
            "stage_park_x_mm": S.P2_STAGE_PARK_X * 1000.0, "stage_travel_mm": S.P2_STAGE_TRAVEL * 1000.0,
            "gear_bore_diameter_mm": 5.2, "radial_clearance_mm": 0.1,
            "flat_lift_gesture": p2.FLAT, "transport_gesture": p2.TRANSPORT, "release_blend": p2.RELEASE_FRAC,
        },
        "summary": {
            "passed": passed, "total": N_TRIALS, "success_rate": round(passed / N_TRIALS, 4), "all_20_pass": passed == N_TRIALS,
            "all_frames_identical": len(hashes) == 1, "unique_frame_hashes": len(hashes),
            "wall_seconds": round(time.time() - t0, 2),
            "condition": "20/20 PASS" if passed == N_TRIALS else f"{passed}/{N_TRIALS} pass — NOT 20/20",
        },
        "trials": trials,
    }
    (OUT / "p2_formal_20.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    with (OUT / "p2_formal_20.csv").open("w", newline="", encoding="utf-8") as fh:
        cols = ["trial", "run_id", "verdict", "pass", "pin_travel_mm", "pin_up_force_max_n", "lift_peak_mm",
                "tilt_at_target_deg", "offA_at_target_mm", "stage_travel_max_mm", "deploy_gear_displacement_mm",
                "deploy_gear_contact_frames", "insertion_depth_max_mm", "insertion_offA_mm", "insertion_tilt_deg",
                "p2_force_peak_all_n", "release_hand_clear_fraction", "seat_fraction", "final_tilt_deg", "final_offA_mm",
                "final_drift_mm", "final_speed_m_s", "finite", "solver_warnings", "frames", "frames_sha256"]
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(trials)
    print(doc["summary"])
    return doc


if __name__ == "__main__":
    main()
