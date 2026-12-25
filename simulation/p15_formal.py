"""P1.5 formal 20-trial repeatability study (same parameters and controller, no tuning)."""
from __future__ import annotations

import csv
import hashlib
import json
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

from . import p15, scene as S

ROOT = S.ROOT
OUT = ROOT / "experiments"
TZ = timezone(timedelta(hours=8))
N_TRIALS = 20


def main() -> dict:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    trials = []
    for i in range(1, N_TRIALS + 1):
        run_id = f"p15-formal-{i:02d}"
        tr = p15.run_p15(write=False, run_id=run_id, fault=None)
        s = tr["summary"]
        m = s["metrics"]
        checks_ok = all(c["status"] == "pass" for c in s["checks"])
        ok = bool(s["verdict"] == "pass" and checks_ok and m["finite"] and m["solver_warnings"] == 0)
        payload = json.dumps(tr["frames"], sort_keys=True, separators=(",", ":")).encode("utf-8")
        trials.append({
            "trial": i, "run_id": run_id, "verdict": s["verdict"], "pass": ok,
            "checks_all_pass": checks_ok,
            "pin_travel_mm": m["pin_travel_mm"], "pin_top_min_mm": m["pin_top_min_mm"],
            "pin_up_force_max_n": m["pin_up_force_max_n"], "gear_rise_during_retract_mm": m["gear_rise_during_retract_mm"],
            "grasp_hand_force_mean_n": m["grasp_hand_force_mean_n"],
            "lift_peak_mm": m["lift_peak_mm"], "lift_hold_mean_mm": m["lift_hold_mean_mm"],
            "free_clearance_min_mm": m["free_clearance_min_mm"],
            "target_distance_max_mm": m["target_distance_max_mm"],
            "horizontal_offset_at_lift_mm": m["horizontal_offset_at_lift_mm"],
            "hold_contact_fraction": m["hold_contact_fraction"], "hold_min_hand_force_n": m["hold_min_hand_force_n"],
            "hold_max_gear_speed_m_s": m["hold_max_gear_speed_m_s"],
            "final_pos_mm": m["final_pos_mm"], "finite": m["finite"], "solver_warnings": m["solver_warnings"],
            "frames": len(tr["frames"]), "frames_sha256": hashlib.sha256(payload).hexdigest(),
            "wall_seconds": tr["summary"]["stats"].get("wall_seconds"),
        })
        print(f"trial {i:02d}/{N_TRIALS}: {'PASS' if ok else 'FAIL'} pin {m['pin_travel_mm']:.2f} mm, "
              f"lift {m['lift_peak_mm']:.2f} mm, target {m['target_distance_max_mm']:.2f} mm, "
              f"hash {trials[-1]['frames_sha256'][:10]}")
    passed = sum(1 for t in trials if t["pass"])
    hashes = {t["frames_sha256"] for t in trials}
    doc = {
        "schema": "bhl.p15_formal_20.v1",
        "created_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "study": "P1.5 formal 20-trial repeatability — retractable pin + hand-only free lift + free transport hold",
        "protocol": (
            "20 independent fresh MuJoCo runs; identical model, parameters, state machine, controller and timing; "
            "no per-trial tuning, no skipped/failed trials, no selected subset. All 20 executed sequentially."
        ),
        "parameters": {
            "dt_ms": 1.0, "duration_s": 11.0, "pin_mass_kg": 0.030, "pin_travel_mm": 12.0,
            "pin_friction_mu": 0.005, "pin_servo_kp": 20000, "pin_servo_kv": 180, "pin_force_limit_n": 100.0,
            "hand_kp": 3.0, "hand_force_limit_nm": 1.2, "hand_friction_mu": 1.3,
            "gear_mass_kg": 0.0202, "target_xy_m": list(p15.TARGET_XY), "target_radius_mm": 8.0,
            "grasp_gesture": {"fingers": list(p15.GRASP), "thumb": list(p15.THUMB)},
            "lift_gesture": {"fingers": list(p15.LIFT), "thumb": list(p15.THUMB)},
            "transport_ring_targets": [[20, 90], [18, 90], [18, 94]],
        },
        "summary": {
            "passed": passed, "total": N_TRIALS, "success_rate": round(passed / N_TRIALS, 4),
            "all_20_pass": passed == N_TRIALS,
            "all_frames_identical": len(hashes) == 1,
            "unique_frame_hashes": len(hashes),
            "wall_seconds": round(time.time() - t0, 2),
            "condition": "20/20 PASS" if passed == N_TRIALS else f"{passed}/{N_TRIALS} pass — NOT 20/20",
        },
        "trials": trials,
    }
    (OUT / "p15_formal_20.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    with (OUT / "p15_formal_20.csv").open("w", newline="", encoding="utf-8") as fh:
        cols = ["trial", "run_id", "verdict", "pass", "pin_travel_mm", "pin_top_min_mm", "pin_up_force_max_n",
                "gear_rise_during_retract_mm", "lift_peak_mm", "lift_hold_mean_mm", "free_clearance_min_mm",
                "target_distance_max_mm", "horizontal_offset_at_lift_mm", "hold_contact_fraction",
                "hold_min_hand_force_n", "hold_max_gear_speed_m_s", "finite", "solver_warnings", "frames", "frames_sha256"]
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader(); w.writerows(trials)
    print(doc["summary"])
    return doc


if __name__ == "__main__":
    main()
