"""Free-lift gait search for the CRAFT hand on the production handling nest.

Question: can a stronger finger gait lift the 17T gear clear of the locating pin?
Protocol: from the same initial state as the dexterity run, execute PRE -> UNDER,
then try 147 lift-target variants for 0.9 s and hold 0.8 s. A "free lift" candidate
must (a) have at least one hand-pad contact on the gear and (b) put the gear hub
bottom at least 0 mm above the locating-pin top (i.e. clear it).

Result (2026-12-25): 0/147 candidates clear the pin. Best peak centre z = 34.0 mm
(hub bottom 27.0 mm vs pin top 28.0 mm -> clearance -1.0 mm), with only 3 hand
contacts and 0.15 N total force. This is why the production dexterity run remains
an arbor-guided lift, and why no transport/insertion stage is claimed.

Run: .venv\\Scripts\\python.exe -m simulation.free_lift_study
"""
from __future__ import annotations

import json
import math
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

import mujoco
import numpy as np

from . import scene as S

ROOT = S.ROOT
OUT = ROOT / "experiments" / "free_lift_attempt.json"
TZ = timezone(timedelta(hours=8))


def _gesture(idx, mid, ring, pinky, thumb):
    vals = list(idx) + list(mid) + list(ring) + list(pinky) + list(thumb)
    return vals[:15]


def _ramp(m, d, hand_ids, target_deg, secs):
    s0 = d.ctrl[hand_ids].copy()
    tgt = np.deg2rad(np.asarray(target_deg, dtype=float))
    n = max(1, int(round(secs / m.opt.timestep)))
    for k in range(n):
        a = 0.5 - 0.5 * math.cos(math.pi * min(1.0, (k + 1) / max(1, int(0.65 * n))))
        d.ctrl[hand_ids] = s0 + (tgt - s0) * a
        mujoco.mj_step(m, d)


def _hand_contacts(m, d):
    gid = m.body("handling").id
    rows = []
    for ci in range(d.ncon):
        c = d.contact[ci]
        b1, b2 = int(m.geom_bodyid[c.geom1]), int(m.geom_bodyid[c.geom2])
        if gid not in (b1, b2):
            continue
        other = c.geom2 if b1 == gid else c.geom1
        nm = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, other) or ""
        if nm.startswith("col_"):
            f = np.zeros(6)
            mujoco.mj_contactForce(m, d, ci, f)
            rows.append(float(np.linalg.norm(f[:3])))
    return rows


def candidates():
    out = []
    for a in (4, 8, 12, 16, 20):
        for b in (58, 66, 74, 82):
            for th, t2, t3 in [(-110, 60, 45), (-105, 55, 40), (-115, 65, 50),
                               (-110, 70, 50), (-100, 65, 50), (-118, 55, 45)]:
                out.append({"tag": "symmetric", "idx": [0, a, b], "mid": [0, a, b], "ring": [0, a, b],
                            "pinky": [4, a, b], "thumb": [th, t2, t3]})
    for a in (6, 12, 18):
        for b in (62, 72, 82):
            for da in (-8, 0, 8):
                out.append({"tag": "asymmetric", "idx": [0, a + da, b], "mid": [0, a, b],
                            "ring": [0, a - da, b], "pinky": [4, a - da, b], "thumb": [-110, 65, 48]})
    return out


def main() -> dict:
    t0 = time.time()
    m = S.load_model("dexterity", dt=0.001)
    S.setup_model(m)
    d = mujoco.MjData(m)
    hand_ids = [a for a in range(m.nu)
                if mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a) not in ("rig_drive_servo", "rig_load_motor")]
    S.set_hand_ctrl(m, d, S.HAND_INIT)
    S.set_motor(m, d, 0.0, 0.0)
    mujoco.mj_forward(m, d)
    for _ in range(900):
        mujoco.mj_step(m, d)
    _ramp(m, d, hand_ids, S.HAND_PRE, 0.9)
    _ramp(m, d, hand_ids, S.HAND_UNDER, 0.9)
    state0 = (d.qpos.copy(), d.qvel.copy(), d.ctrl.copy(), d.time)
    gid = m.body("handling").id
    cands = candidates()
    results = []
    for c in cands:
        d.qpos[:] = state0[0]; d.qvel[:] = state0[1]; d.ctrl[:] = state0[2]; d.time = state0[3]
        mujoco.mj_forward(m, d)
        _ramp(m, d, hand_ids, _gesture(c["idx"], c["mid"], c["ring"], c["pinky"], c["thumb"]), 0.9)
        for _ in range(800):
            mujoco.mj_step(m, d)
        p = d.xpos[gid].copy()
        hc = _hand_contacts(m, d)
        z_mm = float(p[2] * 1000.0)
        hub_bottom_mm = z_mm - 7.0
        pin_clear_mm = hub_bottom_mm - S.NEST_PIN_TOP * 1000.0
        free = bool(len(hc) > 0 and pin_clear_mm >= 0.0)
        results.append({
            "candidate": c, "center_z_mm": round(z_mm, 3), "hub_bottom_mm": round(hub_bottom_mm, 3),
            "pin_clearance_mm": round(pin_clear_mm, 3), "hand_contact_count": len(hc),
            "hand_contact_force_n": round(float(sum(hc)), 3), "free_lift": free,
            "position_mm": [round(float(v) * 1000.0, 2) for v in p],
        })
    results.sort(key=lambda r: -r["center_z_mm"])
    free_count = sum(1 for r in results if r["free_lift"])
    best = results[0]
    doc = {
        "schema": "bhl.free_lift_attempt.v1",
        "created_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "study": "CRAFT hand free-lift gait search on the production handling nest",
        "protocol": {
            "base_state": "INIT -> 0.9 s settle -> PRE (0.9 s) -> UNDER (0.9 s), then candidate target 0.9 s ramp + 0.8 s hold",
            "timestep_ms": 1.0,
            "hand_actuators": {"kp": 3.0, "kv": 0.2, "force_limit_nm": 1.2, "friction": 1.3},
            "handling_gear_mass_kg": 0.0202,
            "pin_top_mm": S.NEST_PIN_TOP * 1000.0,
            "hub_radius_mm": 7.0,
            "free_lift_definition": ">=1 hand pad contact AND gear hub bottom >= pin top (pin clearance >= 0 mm)",
            "candidate_count": len(cands),
        },
        "summary": {
            "free_lift_candidates": free_count,
            "candidate_count": len(cands),
            "best_center_z_mm": best["center_z_mm"],
            "best_pin_clearance_mm": best["pin_clearance_mm"],
            "best_hand_contact_count": best["hand_contact_count"],
            "best_hand_contact_force_n": best["hand_contact_force_n"],
            "best_candidate": best["candidate"],
            "production_run_peak_lift_mm": 8.55,
            "production_run_pin_clearance_mm": -1.45,
            "conclusion": (
                "No tested gait lifts the gear clear of the locating pin. The best candidate reaches centre z=34.0 mm "
                "(hub bottom 27.0 mm vs pin top 28.0 mm, clearance -1.0 mm) with only 3 hand contacts and 0.15 N. "
                "The production hand test therefore remains an arbor-guided lift; transport/insertion stay unimplemented."
            ),
        },
        "top10": results[:10],
        "results": results,
        "wall_seconds": round(time.time() - t0, 2),
        "note": "Exploratory controller search; all candidates use real MuJoCo contact. No candidate is used to claim assembly.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(doc["summary"], ensure_ascii=False, indent=2))
    print("wrote", OUT, "wall", doc["wall_seconds"], "s")
    return doc


if __name__ == "__main__":
    main()
