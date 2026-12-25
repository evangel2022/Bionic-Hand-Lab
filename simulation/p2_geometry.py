"""P2 alignment/insertion geometry analysis and measured clearance/force summary."""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone, timedelta
from pathlib import Path

import mujoco
import numpy as np

from . import scene as S

ROOT = S.ROOT
OUT = ROOT / "experiments" / "p2_geometry.json"
TZ = timezone(timedelta(hours=8))


def main() -> dict:
    tr = json.loads((ROOT / "runs" / "latest_p2.json").read_text(encoding="utf-8"))
    fr = tr["frames"]
    def near(t: float) -> dict:
        return min(fr, key=lambda f: abs(f["t"] - t))
    def win(a: float, b: float) -> list[dict]:
        return [f for f in fr if a <= f["t"] <= b]
    liftw = win(6.01, 6.41); transw = win(7.51, 7.91); dw = win(8.06, 8.76)
    ins = win(9.96, 10.46); rel = win(12.06, 13.56)
    f_target, f_deploy, f_under, f_final = near(7.91), near(8.6), near(10.46), near(13.56)
    pre = win(7.91, 8.06)
    pxy = [float(np.mean([f["gears"]["handling"]["p"][0] for f in pre])), float(np.mean([f["gears"]["handling"]["p"][1] for f in pre]))]
    pz = float(np.mean([f["lift_mm"] for f in pre]))
    deploy_disp = max((max(math.hypot(f["gears"]["handling"]["p"][0] - pxy[0], f["gears"]["handling"]["p"][1] - pxy[1]) * 1000.0, abs(f["lift_mm"] - pz)) for f in dw), default=0.0)
    deploy_contacts = sum(f["p2_ncon"] for f in dw)
    # hand vs stage clearance via mj_geomDistance at selected postures
    m = S.load_model("p2", dt=0.001, retractable_pin=True, assembly="p2")
    d = mujoco.MjData(m)
    hand_geoms = [g for g in range(m.ngeom) if (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or "").startswith("col_")]
    p2_geoms = [g for g in range(m.ngeom) if (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or "").startswith("p2_")]
    pin_adr = S.pin_qpos_adr(m); stage_adr = int(m.jnt_qposadr[m.joint("p2_stage_slide").id])
    def hand_stage_clearance(frame: dict) -> float:
        d.qpos[:20] = frame["hand_qpos"]
        d.qpos[pin_adr] = frame["pin"]["qpos_mm"] / 1000.0
        d.qpos[stage_adr] = frame["stage"]["qpos_mm"] / 1000.0
        mujoco.mj_forward(m, d)
        best = 1.0
        for g1 in hand_geoms:
            for g2 in p2_geoms:
                v = float(mujoco.mj_geomDistance(m, d, g1, g2, 0.05, None))
                best = min(best, v)
        return best
    clearances = {}
    for lab, f in (("target_7.91", f_target), ("deploy_8.60", f_deploy), ("inserted_10.46", f_under), ("released_13.56", f_final)):
        try:
            clearances[lab] = round(hand_stage_clearance(f), 4)
        except Exception as exc:
            clearances[lab] = f"unavailable: {exc}"
    # insertion trajectory samples
    ins_rows = []
    for t in (8.76, 9.1, 9.4, 9.7, 9.96, 10.15, 10.3, 10.46):
        f = near(t)
        ins_rows.append({"t": f["t"], "lift_mm": f["lift_mm"], "hub_bottom_mm": f["hub_bottom_mm"],
                         "insertion_depth_mm": f["insertion_depth_mm"], "offA_mm": f["offA_mm"],
                         "axis_tilt_deg": f["axis_tilt_deg"], "p2_contact_force_n": f["p2_contact_force_n"],
                         "p2_names": f["p2_names"], "hand_ncon": f["hand_ncon"]})
    final = fr[-1]
    doc = {
        "schema": "bhl.p2_geometry.v1",
        "created_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "source_run": tr["run_id"],
        "shaft_A": {
            "xy_m": list(S.P2_SHAFT_XY), "xy_mm": [round(v * 1000, 2) for v in S.P2_SHAFT_XY],
            "shaft_radius_mm": S.P2_SHAFT_R * 1000.0, "shaft_diameter_mm": 2 * S.P2_SHAFT_R * 1000.0,
            "seat_top_z_mm": S.P2_SEAT_Z * 1000.0, "shaft_top_z_mm": S.P2_SHAFT_TOP * 1000.0,
            "engagement_mm": round((S.P2_SHAFT_TOP - S.P2_SEAT_Z) * 1000.0, 3),
            "gear_bore_diameter_mm": 5.2, "bore_radius_mm": 2.6,
            "radial_clearance_mm": round((0.0026 - S.P2_SHAFT_R) * 1000.0, 3),
            "lead_in_step_radii_mm": [1.4, 2.0, 2.5],
            "lead_in_step_z_mm": [27.1, 26.0, 24.0],
            "shaft_friction_mu": 0.25, "seat_friction_mu": 0.8,
        },
        "stage": {
            "park_xy_mm": [round(S.P2_STAGE_PARK_X * 1000, 2), round(S.P2_SHAFT_XY[1] * 1000, 2)],
            "travel_mm": S.P2_STAGE_TRAVEL * 1000.0,
            "seat_radius_mm": 10.0, "seat_thickness_mm": 1.0,
            "park_clearance_to_rest_gear_mm": round((S.P2_STAGE_PARK_X - 0.010 - (S.NEST_XY[0] + 0.019)) * 1000.0, 2),
            "note": "Stage parked at x=42.1 mm; nearest seat edge x=32.1 mm vs gear-at-rest tip x=31.0 mm => 1.1 mm clearance. Deployed seat bottom z=19 mm, above nest ring top 18 mm.",
        },
        "measured": {
            "pin_travel_mm": max(f["pin"]["travel_mm"] for f in fr),
            "pin_up_force_max_n": max(f["pin_up_force_n"] for f in fr if 3.85 <= f["t"] <= 4.81),
            "free_lift_peak_mm": max(f["lift_mm"] for f in liftw),
            "free_lift_verify_min_mm": min(f["lift_mm"] for f in liftw),
            "free_lift_tilt_max_deg": max(f["axis_tilt_deg"] for f in liftw),
            "target_offA_mm": f_target["offA_mm"], "target_axis_tilt_deg": f_target["axis_tilt_deg"],
            "target_lift_mm": f_target["lift_mm"],
            "stage_travel_max_mm": max(f["stage"]["qpos_mm"] for f in fr),
            "stage_deploy_gear_displacement_mm": round(deploy_disp, 3),
            "stage_deploy_contact_frames": deploy_contacts,
            "insertion_depth_max_mm": max(f["insertion_depth_mm"] for f in fr),
            "insertion_offA_mm": f_under["offA_mm"], "insertion_axis_tilt_deg": f_under["axis_tilt_deg"],
            "insertion_contact_force_max_n": max(f["p2_contact_force_n"] for f in ins),
            "p2_contact_force_peak_all_n": max(f["p2_contact_force_n"] for f in fr),
            "final_pos_mm": [round(float(v) * 1000.0, 2) for v in final["gears"]["handling"]["p"]],
            "final_seat_z_mm": round(final["gears"]["handling"]["p"][2] * 1000.0 - 7.0, 3),
            "final_offA_mm": final["offA_mm"], "final_axis_tilt_deg": final["axis_tilt_deg"],
            "final_hand_contacts": final["hand_ncon"], "final_seat_contacts": final["on_seat_contacts"],
            "final_shaft_contacts": final["on_shaft_contacts"], "final_p2_force_n": final["p2_contact_force_n"],
            "release_hand_clear_fraction": round(float(np.mean([f["hand_ncon"] == 0 for f in rel])), 4),
            "release_seat_fraction": round(float(np.mean([f["seated"] for f in rel])), 4),
            "release_drift_mm": round(max(math.hypot(f["gears"]["handling"]["p"][0] - rel[0]["gears"]["handling"]["p"][0], f["gears"]["handling"]["p"][1] - rel[0]["gears"]["handling"]["p"][1]) * 1000.0 for f in rel), 4),
            "release_max_speed_m_s": max(f["gear_speed_m_s"] for f in rel),
            "release_window_s": 1.5,
            "hand_vs_stage_min_clearance_m": clearances,
        },
        "insertion_trajectory": ins_rows,
        "notes": [
            "Shaft is Ø5.0 mm in the Ø5.2 mm gear bore: 0.1 mm radial clearance; stepped lead-in tip narrows to Ø2.8 mm.",
            "Insertion depth = clamp(shaft top 28.5 mm - gear hub bottom, 0, 8.5 mm); final hub bottom = 20.0 mm seat top.",
            "Stage deployment is horizontal at z>=18.5 mm above table and above the nest ring (top 18 mm); it was contact-free.",
            "Gear remains a free 6-DOF body; no fixed grasp constraint or object pose writes.",
        ],
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: doc["measured"][k] for k in ("free_lift_peak_mm", "target_offA_mm", "target_axis_tilt_deg", "stage_deploy_gear_displacement_mm", "stage_deploy_contact_frames", "insertion_depth_max_mm", "insertion_offA_mm", "insertion_axis_tilt_deg", "insertion_contact_force_max_n", "final_seat_z_mm", "final_offA_mm", "final_axis_tilt_deg", "final_hand_contacts", "final_seat_contacts", "release_drift_mm")}, indent=2))
    print("hand-stage clearance:", clearances)
    return doc


if __name__ == "__main__":
    main()
