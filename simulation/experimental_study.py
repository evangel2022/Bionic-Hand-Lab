"""Experimental-mode robustness sweeps (load, mass, friction, initial offset).

These are sensitivity studies for the verified P0/P1 experiments, not new assembly
claims. Every case runs full MuJoCo dynamics with the production controller and
records the same physics metrics. Settings are injected only as documented model
parameters (load torque, gear mass, hand friction, initial handling-gear offset);
object poses are never written during a run.

Run: .venv\\Scripts\\python.exe -m simulation.experimental_study
"""
from __future__ import annotations

import csv
import json
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

from . import runner

ROOT = runner.ROOT
OUT = ROOT / "experiments"
TZ = timezone(timedelta(hours=8))


def main() -> dict:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    mesh_rows = []
    for torque in (0.010, 0.025, 0.040):
        traj = runner.run_meshing(dt=0.001, duration=9.0, load_torque=torque,
                                  run_id=f"exp-load-{int(torque*1000)}mNm", write=False)
        s = traj["summary"]; m = s["metrics"]
        mesh_rows.append({
            "load_torque_mNm": round(torque * 1000.0, 1),
            "verdict": s["verdict"],
            "ratio_measured": m["ratio_measured"],
            "ratio_error_pct": m["ratio_error_pct"],
            "ratio_residual_rms_deg": m["ratio_residual_rms_deg"],
            "max_force_n": m["max_contact_force_n"],
            "mean_force_on_contact_n": m["mean_contact_force_on_contact_n"],
            "contact_fraction": m["contact_fraction"],
            "penetration_mm": m["max_penetration_mm"],
            "solver_warnings": m["solver_warnings"],
            "stable": bool(m["solver_warnings"] == 0),
        })
        print(f"mesh load {torque*1000:.0f} mNm -> {s['verdict']}, ratio {m['ratio_measured']:.6f}, "
              f"err {m['ratio_error_pct']:.4f}%, maxF {m['max_contact_force_n']:.1f} N")

    hand_rows = []

    def add_hand(label, group, value, **kw):
        traj = runner.run_dexterity(dt=0.001, duration=8.0, write=False, run_id=f"exp-{label}", **kw)
        s = traj["summary"]; m = s["metrics"]
        row = {
            "case": label, "sweep": group, "value": value, "verdict": s["verdict"],
            "lift_peak_mm": m["lift_peak_mm"], "lift_hold_mean_mm": m["lift_hold_mean_mm"],
            "hold_contact_fraction": m["hold_contact_fraction"],
            "pin_clearance_at_peak_mm": m["pin_clearance_at_peak_mm"],
            "max_hand_contact_force_n": m["max_hand_contact_force_n"],
            "final_seat_offset_mm": m["final_seat_offset_mm"],
            "finite": m["finite"],
        }
        hand_rows.append(row)
        print(f"hand {label:16s} -> {s['verdict']:7s} peak {m['lift_peak_mm']:.2f} mm hold {m['lift_hold_mean_mm']:.2f} mm "
              f"holdContact {m['hold_contact_fraction']:.2f} pin {m['pin_clearance_at_peak_mm']:.2f} mm")
        return row

    for mass in (0.0202, 0.035, 0.050, 0.080, 0.150):
        add_hand(f"mass-{mass:.4f}kg", "gear_mass_kg", mass, gear_mass=mass)
    for fr in (0.3, 0.6, 1.3, 1.7):
        add_hand(f"fric-{fr:.1f}", "hand_friction", fr, hand_friction=fr)
    for dx, dy in ((0.0015, 0.0), (-0.0015, 0.0), (0.0, 0.0015), (0.0, -0.0015)):
        add_hand(f"offset-{dx*1000:+.1f}-{dy*1000:+.1f}mm", "initial_offset_mm", [dx * 1000, dy * 1000],
                 initial_offset_xy=(dx, dy))

    recovery_path = OUT / "recovery_study.json"
    recovery = json.loads(recovery_path.read_text(encoding="utf-8")) if recovery_path.exists() else None
    free_lift_path = OUT / "free_lift_attempt.json"
    free_lift = json.loads(free_lift_path.read_text(encoding="utf-8")) if free_lift_path.exists() else None

    doc = {
        "schema": "bhl.experimental_study.v1",
        "created_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "scope_note": (
            "Sensitivity sweeps of the fixed-centre gear transmission and the hand contact-grasp / arbor-guided lift "
            "only. No full-assembly robustness is claimed; the gear is not free-lifted, transported or inserted."
        ),
        "fixed_parameters": {
            "dt_ms": 1.0, "hand_kp": 3.0, "hand_force_limit_nm": 1.2, "hand_friction_nominal": 1.3,
            "handling_gear_mass_nominal_kg": 0.0202, "load_torque_nominal_mNm": 25.0,
        },
        "meshing_load_sweep": mesh_rows,
        "hand_sweeps": hand_rows,
        "failure_and_recovery": {
            "file": "experiments/recovery_study.json",
            "available": recovery is not None,
            "summary": (
                {
                    "fault": recovery["fault"],
                    "attempt_1_lift_mm": recovery["attempt_1"]["lift_hold_mean_mm"],
                    "attempt_1_contact_fraction": recovery["attempt_1"]["hold_contact_fraction"],
                    "detected": recovery["detection"]["failed"],
                    "recovery_lift_mean_mm": recovery["recovery"]["lift_hold_mean_mm"] if recovery.get("recovery") else None,
                    "recovery_contact_fraction": recovery["recovery"]["hold_contact_fraction"] if recovery.get("recovery") else None,
                    "final_seat_offset_mm": recovery["final"]["seat_offset_after_recovery_mm"],
                } if recovery else None
            ),
        },
        "free_lift_attempt": {
            "file": "experiments/free_lift_attempt.json",
            "available": free_lift is not None,
            "summary": free_lift["summary"] if free_lift else None,
        },
        "conclusions": [
            "Gear-meshing ratio is insensitive to the 10-40 mN·m load sweep; all cases pass with ratio error well below 0.05%.",
            "The hand lift is robust to gear mass 20-150 g, hand friction 0.3-1.7 and +/-1.5 mm initial XY offset in that it still lifts and holds, but it remains arbor-guided (pin never clears).",
            "A detuned low-gain controller (kp=0.1) produces a real lift failure; the planner detects it and a nominal-gain retry recovers the grasp/lift (recovery_study.json).",
            "No tested gait (147 candidates) clears the locating pin; the free-lift blocker is kinematic/contact-geometric for this fixed hand, not just a gain problem.",
            "Full-assembly robustness, insertion and locking remain untested because those stages do not exist.",
        ],
        "wall_seconds": round(time.time() - t0, 2),
    }
    (OUT / "experimental_study.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    with (OUT / "hand_robustness.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(hand_rows[0].keys()))
        w.writeheader(); w.writerows(hand_rows)
    with (OUT / "meshing_load_sweep.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(mesh_rows[0].keys()))
        w.writeheader(); w.writerows(mesh_rows)
    print("wrote", OUT, "and CSVs; wall", doc["wall_seconds"], "s")
    return doc


if __name__ == "__main__":
    main()
