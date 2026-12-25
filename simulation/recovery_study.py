"""Controller-fault recovery study: detect a failed low-gain grasp and retry with nominal gains.

This is a *failure-detection / recovery* demonstration on the hand dexterity test, not
a full-assembly recovery. Fault injected: all 15 hand position servos are detuned to
kp = 0.1 N·m/rad (nominal 3.0), so the fingers cannot close and the lift guard fails.
The planner detects the failure at `lift` from physics state (lift / pin clearance),
then the controller restores nominal gains, re-opens, re-approaches and re-grasps the
same free gear. No object state is written; the gear remains a free body throughout.

Run: .venv\\Scripts\\python.exe -m simulation.recovery_study
Output: experiments/recovery_study.json
"""
from __future__ import annotations

import json
import math
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

import mujoco
import numpy as np

from . import planner as P
from . import scene as S

ROOT = S.ROOT
OUT = ROOT / "experiments" / "recovery_study.json"
TZ = timezone(timedelta(hours=8))


def _hand_ids(m):
    return [a for a in range(m.nu)
            if mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a) not in ("rig_drive_servo", "rig_load_motor")]


def _ramp(m, d, ids, target_deg, secs):
    s0 = d.ctrl[ids].copy()
    tgt = np.deg2rad(np.asarray(target_deg, dtype=float))
    n = max(1, int(round(secs / m.opt.timestep)))
    for k in range(n):
        a = 0.5 - 0.5 * math.cos(math.pi * min(1.0, (k + 1) / max(1, int(0.65 * n))))
        d.ctrl[ids] = s0 + (tgt - s0) * a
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


def _hold_stats(m, d, ids, ctrl_deg, secs):
    """Hold a target and sample lift / contact at 60 Hz."""
    zs, ncs, fs, ps = [], [], [], []
    n = int(round(secs / m.opt.timestep))
    for k in range(n):
        mujoco.mj_step(m, d)
        if k % 16 == 0:
            p = d.xpos[m.body("handling").id].copy()
            hc = _hand_contacts(m, d)
            zs.append(float((p[2] - S.HANDLING_Z) * 1000.0))
            ncs.append(len(hc)); fs.append(float(sum(hc))); ps.append(p)
    p = d.xpos[m.body("handling").id].copy()
    return {
        "lift_peak_mm": round(max(zs + [(p[2] - S.HANDLING_Z) * 1000.0]), 3),
        "lift_hold_mean_mm": round(float(np.mean(zs)), 3),
        "hold_contact_fraction": round(float(np.mean([n > 0 for n in ncs])), 3),
        "max_hand_contact_force_n": round(max(fs + [0.0]), 3),
        "hand_contact_frames": int(sum(1 for n in ncs if n > 0)),
        "pin_clearance_at_peak_mm": round((S.HANDLING_Z - 0.007 + max(zs + [(p[2] - S.HANDLING_Z) * 1000.0]) / 1000.0 - S.NEST_PIN_TOP) * 1000.0, 3),
        "final_pos_mm": [round(float(v) * 1000.0, 2) for v in p],
    }


def _attempt(m, d, ids, label, kp, settle_s=0.0):
    """Run PRE -> UNDER -> LIFT -> 1.4 s hold. Returns stats and peak time."""
    if settle_s:
        for _ in range(int(round(settle_s / m.opt.timestep))):
            mujoco.mj_step(m, d)
    _ramp(m, d, ids, S.HAND_PRE, 0.9)
    _ramp(m, d, ids, S.HAND_UNDER, 0.9)
    _ramp(m, d, ids, S.HAND_LIFT, 1.0)
    st = _hold_stats(m, d, ids, S.HAND_LIFT, 1.4)
    st["label"] = label
    st["kp"] = kp
    return st


def main() -> dict:
    t0 = time.time()
    m = S.load_model("dexterity", dt=0.001)
    S.setup_model(m, kp=0.1, kv=0.2, force=1.2, hand_friction=1.3)
    d = mujoco.MjData(m)
    ids = _hand_ids(m)
    S.set_hand_ctrl(m, d, S.HAND_INIT)
    S.set_motor(m, d, 0.0, 0.0)
    mujoco.mj_forward(m, d)
    for _ in range(int(round(0.9 / m.opt.timestep))):
        mujoco.mj_step(m, d)

    attempt1 = _attempt(m, d, ids, "attempt_1_low_gain", kp=0.1)
    # Failure detection from physics state via the same planner guard used by the V1.1 plan.
    p = P.TaskPlanner(start="lift")
    p.start("lift")
    obs = p.observe("lift", {
        "pin_clearance_mm": attempt1["pin_clearance_at_peak_mm"],
        "still_held": attempt1["hold_contact_fraction"] > 0.5,
        "lift_peak_mm": attempt1["lift_peak_mm"],
    }, elapsed_s=2.4)
    failed = obs["state"] == "failed"

    recovery = None
    if failed:
        # Recovery policy: restore nominal actuator stiffness, re-open, re-approach, re-grasp.
        S.setup_model(m, kp=3.0, kv=0.2, force=1.2, hand_friction=1.3)
        _ramp(m, d, ids, S.HAND_INIT, 0.9)
        for _ in range(int(round(0.25 / m.opt.timestep))):
            mujoco.mj_step(m, d)
        recovery = _attempt(m, d, ids, "recovery_2_nominal_gain", kp=3.0)
        # Lower, release, retreat so the object is left on the nest.
        _ramp(m, d, ids, S.HAND_UNDER, 1.2)
        _ramp(m, d, ids, S.HAND_PRE, 1.0)
        _ramp(m, d, ids, S.HAND_INIT, 1.0)
        for _ in range(int(round(0.4 / m.opt.timestep))):
            mujoco.mj_step(m, d)
        p0 = d.xpos[m.body("handling").id].copy()
        final_offset = math.hypot(p0[0] - S.NEST_XY[0], p0[1] - S.NEST_XY[1]) * 1000.0
        rec_action = p.begin_recovery(recovered=bool(recovery["lift_hold_mean_mm"] >= 5.0 and recovery["hold_contact_fraction"] > 0.9),
                                        note="nominal gains restored; re-grasp lift mean %.2f mm" % recovery["lift_hold_mean_mm"])
    else:
        final_offset = None
        rec_action = None

    doc = {
        "schema": "bhl.recovery_study.v1",
        "created_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "study": "Hand dexterity: controller-gain fault injection -> physics-state failure detection -> nominal-gain retry",
        "scope_note": "Recovery of a controller-gain fault on the grasp/lift test; NOT full-assembly failure recovery. The gear remains free; no pose writes.",
        "fault": {"type": "controller_gain_detune", "hand_kp_nominal": 3.0, "hand_kp_fault": 0.1,
                  "hand_kv": 0.2, "hand_force_limit_nm": 1.2},
        "attempt_1": attempt1,
        "detection": {"failed": failed, "planner_action": obs, "planner": p.snapshot()},
        "recovery": recovery,
        "recovery_action": rec_action,
        "final": {"seat_offset_after_recovery_mm": round(float(final_offset), 3) if final_offset is not None else None,
                  "final_lift_mm": round(float((d.xpos[m.body("handling").id][2] - S.HANDLING_Z) * 1000.0), 3),
                  "finite": bool(np.isfinite(d.qpos).all())},
        "conclusion": (
            "Detuned kp=0.1 servo gains produce a real lift failure (lift %.2f mm, contact fraction %.2f); the planner "
            "detects timeout at 'lift' and proposes recovery to grasp. After restoring nominal gains, re-opening and "
            "re-approaching, the hand re-grasps and lifts %.2f mm mean (peak %.2f mm), then returns the part. "
            "This demonstrates detection and a controller-level retry for the dexterity test only."
            % (attempt1["lift_hold_mean_mm"], attempt1["hold_contact_fraction"],
               recovery["lift_hold_mean_mm"] if recovery else 0.0, recovery["lift_peak_mm"] if recovery else 0.0)
        ),
        "wall_seconds": round(time.time() - t0, 2),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"attempt1": attempt1, "failed": failed, "obs": obs, "recovery": recovery,
                      "recovery_action": rec_action, "final": doc["final"]}, ensure_ascii=False, indent=2))
    print("wrote", OUT, "wall", doc["wall_seconds"], "s")
    return doc


if __name__ == "__main__":
    main()
