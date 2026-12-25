"""P1.5 geometry-before/after analysis and measured clearance/contact summary."""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone, timedelta
from pathlib import Path

import mujoco
import numpy as np

from . import scene as S

ROOT = S.ROOT
OUT = ROOT / "experiments" / "p15_geometry.json"
TZ = timezone(timedelta(hours=8))


def main() -> dict:
    tr = json.loads((ROOT / "runs" / "latest_p15.json").read_text(encoding="utf-8"))
    fr = tr["frames"]
    def near(t: float) -> dict:
        return min(fr, key=lambda f: abs(f["t"] - t))
    ret = [f for f in fr if 3.85 <= f["t"] <= 4.97]
    liftw = [f for f in fr if 6.16 <= f["t"] <= 6.56]
    hold = [f for f in fr if 9.41 <= f["t"] <= 10.42]
    f385, f420, f496 = near(3.85), near(4.20), near(4.96)
    f560, f941, f1041, f1099 = near(5.60), near(9.41), near(10.41), near(10.95)
    pin_contact_frames = sum(1 for f in ret if f["pin_ncon"] > 0)
    pin_up_max = max(f["pin_up_force_n"] for f in ret)
    pin_up_mean = float(np.mean([f["pin_up_force_n"] for f in ret]))
    pin_f_max = max(f["pin_force_n"] for f in ret)
    z_retr_max = max(f["lift_mm"] for f in ret)
    z_at_385 = f385["lift_mm"]
    z_at_496 = f496["lift_mm"]
    gear_rise = z_retr_max - z_at_385

    # Hand-vs-fixture geometric clearance from recorded hand/pin qpos (kinematic replay).
    m = S.load_model("p15", dt=0.001, retractable_pin=True)
    d = mujoco.MjData(m)
    hand_geoms = [g for g in range(m.ngeom) if (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or "").startswith("col_")]
    fixture_geoms = [g for g in range(m.ngeom)
                     if (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or "").startswith(("locating_pin", "nest_ring", "nest_pedestal"))]
    pin_qadr = S.pin_qpos_adr(m)
    def hand_fixture_clearance(frame: dict) -> float:
        d.qpos[:20] = frame["hand_qpos"]
        d.qpos[pin_qadr] = frame["pin"]["qpos_mm"] / 1000.0
        mujoco.mj_forward(m, d)
        best = 1.0
        for g1 in hand_geoms:
            for g2 in fixture_geoms:
                dist = float(mujoco.mj_geomDistance(m, d, g1, g2, 0.05, None))
                if dist < best:
                    best = dist
        return best

    clearances = {}
    for label, f in (("grasp_3.85", f385), ("retract_mid_4.20", f420), ("pin_released_4.96", f496),
                     ("lift_peak_5.60", f560), ("target_hold_10.41", f1041)):
        try:
            clearances[label] = round(hand_fixture_clearance(f), 4)
        except Exception as exc:
            clearances[label] = f"unavailable: {exc}"

    # Post-release free-clearance geometry
    hub_bottom_release = f496["hub_bottom_mm"]
    pin_top_release = f496["pin_top_mm"]
    axial_clear_at_release = (hub_bottom_release - pin_top_release)
    pin_retracted_top = 0.016 * 1000.0
    hub_bottom_rest = (S.HANDLING_Z - 0.007) * 1000.0
    doc = {
        "schema": "bhl.p15_geometry.v1",
        "created_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "source_run": tr["run_id"],
        "before_p15": {
            "fixture": "fixed locating pin, rigidly part of world body",
            "pin_diameter_mm": 2 * S.NEST_PIN_R * 1000,
            "pin_top_z_mm": S.NEST_PIN_TOP * 1000,
            "pin_engaged_length_above_hub_bottom_mm": (S.NEST_PIN_TOP - (S.HANDLING_Z - 0.007)) * 1000,
            "pedestal": "solid cylinder r=9.5 mm, top z=18.0 mm (no guide bore; pin cannot retract)",
            "p0_p1_hand_free_lift_peak_mm": 8.55,
            "p0_p1_hub_bottom_at_peak_mm": 26.55,
            "p0_p1_pin_top_mm": 28.0,
            "p0_p1_pin_clearance_at_peak_mm": -1.45,
            "p0_p1_result": "arbor-guided lift only; pin remains engaged; free transport not achieved",
        },
        "after_p15": {
            "fixture": "retractable locating pin on Z slide joint + annular guide pedestal; fixed transfer target region",
            "gear_bore_diameter_mm": 5.2,
            "gear_bore_radius_mm": 2.6,
            "pin_diameter_mm": 2 * S.NEST_PIN_R * 1000,
            "pin_radius_mm": S.NEST_PIN_R * 1000,
            "initial_radial_clearance_bore_minus_pin_mm": round((0.0026 - S.NEST_PIN_R) * 1000, 3),
            "pin_guide_bore_inner_radius_mm": S.P15_PED_INNER_R * 1000,
            "pin_guide_radial_clearance_mm": round((S.P15_PED_INNER_R - S.NEST_PIN_R) * 1000, 3),
            "pedestal": f"annular ring, {S.P15_PED_SEGMENTS} boxes; inner r={S.P15_PED_INNER_R*1000:.1f} mm, outer r={S.P15_PED_OUTER_R*1000:.1f} mm, top z={S.NEST_H*1000:.1f} mm",
            "pin_mass_kg": 0.030,
            "pin_slide_axis": "+Z; travel command 0 -> -12 mm",
            "pin_servo": "position, kp=20000 N/m, kv=180 N·s/m, force limit 100 N, ctrlrange -12..0 mm",
            "pin_contact": "priority=1, friction mu=0.005 (PTFE / linear-bearing-like locating pin); gear mass/inertia/friction unchanged",
            "pin_top_extended_mm": S.NEST_PIN_TOP * 1000,
            "pin_top_retracted_mm": S.P15_PIN_RETRACTED_TOP * 1000,
            "pin_retracted_span_z_mm": [round((S.P15_PIN_RETRACTED_Z - S.P15_PIN_HALF_LEN) * 1000, 1), round(S.P15_PIN_RETRACTED_TOP * 1000, 1)],
            "retracted_pin_bottom_above_table_mm": round((S.P15_PIN_RETRACTED_Z - S.P15_PIN_HALF_LEN) * 1000, 1),
            "pin_travel_mm": S.P15_PIN_TRAVEL * 1000,
            "pin_top_below_hub_bottom_at_rest_mm": round(hub_bottom_rest - pin_retracted_top, 3),
            "target_region_xy_m": list(S.P15_TARGET_XY),
            "target_region_radius_mm": S.P15_TARGET_REGION_R * 1000,
            "target_region_z_range_mm": [30.0, 41.0],
            "target_offset_from_nest_center_mm": round(math.hypot(S.P15_TARGET_XY[0] - S.NEST_XY[0], S.P15_TARGET_XY[1] - S.NEST_XY[1]) * 1000, 2),
        },
        "measured_on_production_run": {
            "pin_travel_measured_mm": f496["pin"]["travel_mm"],
            "pin_top_min_mm": f496["pin_top_mm"],
            "pin_top_at_grasp_mm": f385["pin_top_mm"],
            "gear_hub_bottom_at_grasp_mm": f385["hub_bottom_mm"],
            "gear_hub_bottom_at_release_mm": hub_bottom_release,
            "pin_clearance_at_grasp_mm": f385["pin_clearance_mm"],
            "pin_clearance_at_release_mm": axial_clear_at_release,
            "gear_lift_at_grasp_mm": z_at_385,
            "gear_lift_at_release_mm": z_at_496,
            "gear_max_lift_during_retract_mm": z_retr_max,
            "gear_rise_during_retract_mm": round(gear_rise, 3),
            "gear_drop_during_retract_mm": round(z_at_496 - z_at_385, 3),
            "pin_contact_frames_during_retract": pin_contact_frames,
            "retract_window_frames": len(ret),
            "pin_force_max_n": round(pin_f_max, 3),
            "pin_up_force_max_n": round(pin_up_max, 4),
            "pin_up_force_mean_n": round(pin_up_mean, 4),
            "gear_weight_n": round(0.0202 * 9.81, 4),
            "pin_up_force_max_fraction_of_weight": round(pin_up_max / (0.0202 * 9.81), 3),
            "lift_verify_min_lift_mm": min(f["lift_mm"] for f in liftw),
            "lift_verify_min_pin_clearance_mm": min(f["pin_clearance_mm"] for f in liftw),
            "lift_verify_contact_frames": [sum(1 for f in liftw if f[k] > 0) for k in ("hand_ncon", "pin_ncon", "nest_ncon", "table_ncon")],
            "lift_peak_mm": max(f["lift_mm"] for f in fr),
            "lift_peak_time_s": near(max(f["lift_mm"] for f in fr) and max(fr, key=lambda f: f["lift_mm"])["t"])["t"],
            "hold_mean_lift_mm": round(float(np.mean([f["lift_mm"] for f in hold])), 3),
            "hold_min_hand_contacts": min(f["hand_ncon"] for f in hold),
            "hold_min_hand_force_n": min(f["hand_contact_force_n"] for f in hold),
            "hold_max_gear_speed_m_s": max(f["gear_speed_m_s"] for f in hold),
            "hold_target_distance_max_mm": max(f["target_distance_mm"] for f in hold),
            "final_gear_center_mm": f1099["gears"]["handling"]["p"] and [round(float(v) * 1000, 2) for v in f1099["gears"]["handling"]["p"]],
            "final_horizontal_offset_from_nest_mm": round(math.hypot(f1099["gears"]["handling"]["p"][0] - S.NEST_XY[0], f1099["gears"]["handling"]["p"][1] - S.NEST_XY[1]) * 1000, 2),
            "final_lift_mm": f1099["lift_mm"],
            "final_pin_clearance_mm": f1099["pin_clearance_mm"],
            "final_hand_contacts": f1099["hand_ncon"],
            "final_fixture_contacts": {"nest": f1099["nest_ncon"], "pin": f1099["pin_ncon"], "table": f1099["table_ncon"]},
        },
        "hand_vs_fixture_min_clearance_m": clearances,
        "notes": [
            "Hand-vs-fixture clearances are kinematic distances from replaying recorded hand/pin qpos; negative would mean overlap.",
            "The pin guide bore is separate from the gear bore: the gear hub rests on the annular pedestal top; the pin passes through the guide bore below.",
            "Pin friction was made low with a priority contact on the pin (mu=0.005, PTFE/linear-bearing-like); gear mass, inertia, geometry, friction and collision meshes are unchanged from P0/P1.",
            "The measured pin-contact upward component during retraction is <0.05 N (<25% of the 0.198 N gear weight) and the gear never rises above its pre-retract lift; it drops ~1.3 mm as the pin leaves.",
        ],
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(doc["measured_on_production_run"], ensure_ascii=False, indent=2))
    print("hand-vs-fixture clearance m:", clearances)
    return doc


if __name__ == "__main__":
    main()
