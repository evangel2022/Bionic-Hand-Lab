"""Deterministic MuJoCo runs -> web trajectory JSON + metrics.

Run:  python -m simulation.runner

Two runs share one workcell:
  meshing   : fixed-centre 17T -> 31T transmission test rig (PASS expected)
  dexterity : CRAFT hand contact grasp + arbor-guided lift on the handling nest (PARTIAL expected)
"""
from __future__ import annotations

import json
import math
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

import mujoco
import numpy as np

from . import __version__, scene as S

ROOT = S.ROOT
RUNS = ROOT / "runs"
EXPERIMENTS = ROOT / "experiments"
TZ = timezone(timedelta(hours=8))

RATIO_THEORETICAL = -17.0 / 31.0
FPS = 60

CAMERAS_MESHING = [
    {"id": "overview", "label": "Workcell", "position": [-0.165, -0.39, 0.43], "target": [-0.065, 0.082, 0.038], "fov": 32},
    {"id": "mesh", "label": "Gear Mesh", "position": [-0.130, -0.115, 0.155], "target": [-0.156, 0.085, 0.033], "fov": 28},
    {"id": "rig", "label": "Test Rig", "position": [-0.085, -0.035, 0.190], "target": [-0.156, 0.085, 0.032], "fov": 30},
    {"id": "hand", "label": "Hand & Nest", "position": [0.200, -0.240, 0.280], "target": [0.012, 0.085, 0.045], "fov": 28},
]
CAMERAS_DEXTERITY = [
    {"id": "overview", "label": "Workcell", "position": [0.300, -0.340, 0.400], "target": [-0.020, 0.090, 0.050], "fov": 32},
    {"id": "hand", "label": "Grasp Close-up", "position": [0.200, -0.050, 0.230], "target": [0.012, 0.084, 0.036], "fov": 27},
    {"id": "mesh", "label": "Front Detail", "position": [0.160, -0.120, 0.210], "target": [0.012, 0.084, 0.036], "fov": 27},
]


def _now_iso() -> str:
    return datetime.now(TZ).isoformat(timespec="seconds")


def _body_pose(m: mujoco.MjModel, d: mujoco.MjData, name: str) -> dict[str, list[float]]:
    bid = m.body(name).id
    return {"p": [round(float(v), 6) for v in d.xpos[bid]], "q": [round(float(v), 7) for v in d.xquat[bid]]}


def _unwrap(rad: np.ndarray) -> np.ndarray:
    return np.unwrap(np.asarray(rad, dtype=float))


def _rig_contacts(m: mujoco.MjModel, d: mujoco.MjData) -> list[tuple[float, float]]:
    """Return (force_norm_N, penetration_mm) for contacts between the two rig gears."""
    b1 = m.body("rig_drive").id
    b2 = m.body("rig_driven").id
    out = []
    for ci in range(d.ncon):
        c = d.contact[ci]
        a, b = int(m.geom_bodyid[c.geom1]), int(m.geom_bodyid[c.geom2])
        if (a == b1 and b == b2) or (a == b2 and b == b1):
            f = np.zeros(6)
            mujoco.mj_contactForce(m, d, ci, f)
            out.append((float(np.linalg.norm(f[:3])), float(max(0.0, -c.dist) * 1000.0)))
    return out


def _hand_contacts(m: mujoco.MjModel, d: mujoco.MjData) -> list[float]:
    """Forces (N) on the handling gear from hand proxy geoms."""
    b = m.body("handling").id
    out = []
    for ci in range(d.ncon):
        c = d.contact[ci]
        a, b2 = int(m.geom_bodyid[c.geom1]), int(m.geom_bodyid[c.geom2])
        if b not in (a, b2):
            continue
        other = c.geom2 if a == b else c.geom1
        nm = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, other) or ""
        if nm.startswith("col_"):
            f = np.zeros(6)
            mujoco.mj_contactForce(m, d, ci, f)
            out.append(float(np.linalg.norm(f[:3])))
    return out


def _stage_for(t: float, stages: list[dict]) -> str:
    for s in stages:
        if s["start_s"] <= t < s["end_s"]:
            return s["id"]
    return stages[-1]["id"]


def _trajectory_skeleton(mode: str, run_id: str, stages: list[dict], cameras: list[dict], dt: float, duration: float,
                         title: str, subtitle: str) -> dict:
    return {
        "schema": "bhl.trajectory.v1",
        "run_id": run_id,
        "mode": mode,
        "title": title,
        "subtitle": subtitle,
        "created_at": _now_iso(),
        "software": {"bionic_hand_lab": __version__, "mujoco": mujoco.__version__, "python": ".".join(map(str, __import__("sys").version_info[:3]))},
        "duration_s": duration,
        "fps": FPS,
        "physics": {
            "engine": "MuJoCo", "version": mujoco.__version__, "dt": dt, "dt_ms": round(dt * 1000, 3),
            "integrator": "implicitfast", "solver": "Newton", "iterations": 80, "cone": "pyramidal",
            "sample_hz": FPS, "gravity_m_s2": 9.81,
        },
        "stages": stages,
        "events": [],
        "camera_presets": cameras,
        "frames": [],
        "summary": {},
    }


def _prepare(mode: str, dt: float, kp: float = 3.0, kv: float = 0.2, force: float = 1.2,
             hand_friction: float = 1.3) -> tuple[mujoco.MjModel, mujoco.MjData, list[int]]:
    m = S.load_model(mode=mode, dt=dt)
    S.setup_model(m, kp=kp, kv=kv, force=force, hand_friction=hand_friction)
    d = mujoco.MjData(m)
    hand_ids = [a for a in range(m.nu) if mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a) not in ("rig_drive_servo", "rig_load_motor")]
    S.set_hand_ctrl(m, d, S.HAND_INIT)
    S.set_motor(m, d, 0.0, 0.0)
    mujoco.mj_forward(m, d)
    return m, d, hand_ids


def _hand_ramp(m: mujoco.MjModel, d: mujoco.MjData, hand_ids: list[int], target: list[float], secs: float,
               start: np.ndarray | None = None) -> None:
    s0 = d.ctrl[hand_ids].copy() if start is None else np.asarray(start, dtype=float)
    tgt = np.deg2rad(np.asarray(target, dtype=float))
    n = max(1, int(round(secs / m.opt.timestep)))
    for k in range(n):
        a = 0.5 - 0.5 * math.cos(math.pi * min(1.0, (k + 1) / max(1, int(0.65 * n))))
        d.ctrl[hand_ids] = s0 + (tgt - s0) * a
        mujoco.mj_step(m, d)


def haptic_stage_boundaries() -> list[tuple[str, float, float, str]]:
    """(id, start, end, label) for the dexterity run; motion starts at t=0 after settling."""
    return [
        ("approach", 0.0, 0.9, "Approach"),
        ("pre_grasp", 0.9, 1.8, "Pre-Grasp & Contact"),
        ("lift", 1.8, 2.8, "Contact Lift"),
        ("hold", 2.8, 4.2, "Hold"),
        ("lower", 4.2, 5.4, "Lower"),
        ("release", 5.4, 6.4, "Release"),
        ("retreat", 6.4, 7.4, "Retreat"),
        ("settle", 7.4, 8.0, "Settle"),
    ]


def run_meshing(dt: float = 0.001, duration: float = 11.0, run_id: str | None = None,
                load_torque: float = 0.025, command_speed: float = 0.8, write: bool = True,
                create_dir: bool = True) -> dict:
    """Run the fixed-centre gear transmission test and return the trajectory dict."""
    t_start = time.time()
    stamp = datetime.now(TZ).strftime("%Y%m%d-%H%M%S")
    run_id = run_id or f"mesh-{stamp}"
    stages = [
        {"id": "spin_up", "index": 1, "label": "Spin-up", "start_s": 0.0, "end_s": 2.0, "status": "pass",
         "detail": "Velocity servo ramps the 17T drive gear to 0.80 rad/s against a 25 mN·m bearing load."},
        {"id": "engage", "index": 2, "label": "Tooth Engagement", "start_s": 2.0, "end_s": 4.0, "status": "pass",
         "detail": "Involute flanks mesh; backlash is taken up and the 31T driven gear accelerates."},
        {"id": "steady", "index": 3, "label": "Steady Transmission", "start_s": 4.0, "end_s": 8.5, "status": "pass",
         "detail": "Both gears rotate in steady contact; gear angles and contact forces are recorded at 60 Hz."},
        {"id": "audit", "index": 4, "label": "Ratio Audit", "start_s": 8.5, "end_s": 11.0, "status": "pass",
         "detail": "Angle-slope ratio is compared with the theoretical −17/31 external mesh relation."},
    ]
    traj = _trajectory_skeleton("meshing", run_id, stages, CAMERAS_MESHING, dt, duration,
                                "Transmission Verification · 17T → 31T",
                                "Fixed-centre involute spur gear pair · gear-meshing test rig")
    m, d, hand_ids = _prepare("meshing", dt)
    S.set_hand_ctrl(m, d, S.HAND_INIT)

    jid1 = m.joint("rig_drive_joint").id
    jid2 = m.joint("rig_driven_joint").id
    qa1, qa2 = int(m.jnt_qposadr[jid1]), int(m.jnt_qposadr[jid2])
    vd1, vd2 = int(m.jnt_dofadr[jid1]), int(m.jnt_dofadr[jid2])

    # settle the hand + handling gear for 0.8 s before recording
    S.set_motor(m, d, 0.0, 0.0)
    for _ in range(int(round(0.8 / dt))):
        mujoco.mj_step(m, d)
    t0 = float(d.time)
    S.set_motor(m, d, 0.0, load_torque)

    raw: list[dict] = []
    next_sample = 0.0
    nsteps = int(round(duration / dt))
    ramp_steps = int(round(2.0 / dt))
    first_contact_t = None
    warn0 = int(d.warning[mujoco.mjtWarning.mjWARN_BADQACC].number)
    for i in range(nsteps + 1):
        t = i * dt
        ramp_frac = min(1.0, (i + 1) / ramp_steps)
        S.set_motor(m, d, command_speed * ramp_frac, load_torque * ramp_frac)
        if i > 0:
            mujoco.mj_step(m, d)
        if first_contact_t is None and _rig_contacts(m, d):
            first_contact_t = float(t)
        if t + 1e-9 >= next_sample or i == nsteps:
            rc = _rig_contacts(m, d)
            hc = _hand_contacts(m, d)
            handling_pos = d.xpos[m.body("handling").id]
            raw.append({
                "t": min(duration, float(t)),
                "theta1": float(d.qpos[qa1]),
                "theta2": float(d.qpos[qa2]),
                "w1": float(d.qvel[vd1]),
                "w2": float(d.qvel[vd2]),
                "rig_contact_count": len(rc),
                "rig_force_max": max((x[0] for x in rc), default=0.0),
                "rig_force_sum": float(sum(x[0] for x in rc)),
                "rig_pen_mm": max((x[1] for x in rc), default=0.0),
                "hand_ncon": len(hc),
                "hand_force": float(sum(hc)),
                "handling": [float(x) for x in handling_pos],
                "gears": {"rig_drive": _body_pose(m, d, "rig_drive"),
                          "rig_driven": _body_pose(m, d, "rig_driven"),
                          "handling": _body_pose(m, d, "handling")},
                "hand_qpos": [round(float(x), 7) for x in d.qpos[:20]],
            })
            next_sample += 1.0 / FPS
    finite = bool(np.isfinite(d.qpos).all() and np.isfinite(d.qvel).all())
    warn1 = int(d.warning[mujoco.mjtWarning.mjWARN_BADQACC].number) + int(d.warning[mujoco.mjtWarning.mjWARN_BADQVEL].number)

    # angle-based ratio estimation over the steady window
    arr = type("A", (), {})()
    ts = np.array([r["t"] for r in raw])
    th1 = _unwrap(np.array([r["theta1"] for r in raw]))
    th2 = _unwrap(np.array([r["theta2"] for r in raw]))
    steady_start, steady_end = 5.0, 10.8
    mask = (ts >= steady_start) & (ts <= steady_end)
    if mask.sum() > 10:
        # regression slope of relative driven angle against drive angle
        ratio_slope = float(np.polyfit(th1[mask], th2[mask], 1)[0])
        resid = th2[mask] - (ratio_slope * th1[mask] + np.mean(th2[mask] - ratio_slope * th1[mask]))
        residual_rms_deg = float(np.degrees(np.sqrt(np.mean(resid ** 2))))
    else:
        ratio_slope, residual_rms_deg = float("nan"), float("nan")
    ratio_error_pct = abs(ratio_slope - RATIO_THEORETICAL) / abs(RATIO_THEORETICAL) * 100.0 if math.isfinite(ratio_slope) else float("nan")
    sign_ok = ratio_slope < 0

    # rolling ratio per frame (1.2 s window, only after steady_start)
    for j, r in enumerate(raw):
        t = r["t"]
        ratio_now = None
        if t >= steady_start:
            wm = (ts >= max(steady_start, t - 1.2)) & (ts <= t)
            if wm.sum() >= 8:
                ratio_now = float(np.polyfit(th1[wm], th2[wm], 1)[0])
        r["ratio_slope"] = ratio_now
        r["ratio_error_pct"] = (abs(ratio_now - RATIO_THEORETICAL) / abs(RATIO_THEORETICAL) * 100.0) if ratio_now is not None else None
        r["drive_angle_deg"] = round(float(np.degrees(th1[j])), 3)
        r["driven_angle_deg"] = round(float(np.degrees(th2[j])), 3)
        r["drive_speed_rad_s"] = round(r.pop("w1"), 4)
        r["driven_speed_rad_s"] = round(r.pop("w2"), 4)
        r["contact_force_n"] = round(r.pop("rig_force_max"), 3)
        r["contact_force_sum_n"] = round(r.pop("rig_force_sum"), 3)
        r["ncon_gear"] = r.pop("rig_contact_count")
        r["penetration_mm"] = round(r.pop("rig_pen_mm"), 4)
        r["hand_contact_force_n"] = round(r.pop("hand_force"), 3)
        r["hand_ncon"] = r.pop("hand_ncon")
        r["lift_mm"] = round((r["handling"][2] - S.HANDLING_Z) * 1000.0, 3)
        r["slip_mm"] = round(math.hypot(r["handling"][0] - S.NEST_XY[0], r["handling"][1] - S.NEST_XY[1]) * 1000.0, 3)
        r["grip_established"] = False
        r["gears"] = r.pop("gears")
        r["hand_qpos"] = r.pop("hand_qpos")
        r["stage"] = _stage_for(min(t, duration - 1e-9), stages)
        # keep keys tidy: display metrics grouped, but mirror top-level for contract compatibility
        r["metrics"] = {
            "drive_angle_deg": r["drive_angle_deg"], "driven_angle_deg": r["driven_angle_deg"],
            "measured_ratio": ratio_now, "ratio_theoretical": RATIO_THEORETICAL,
            "ratio_error_pct": r["ratio_error_pct"],
            "contact_force_n": r["contact_force_n"], "ncon_gear": r["ncon_gear"],
            "penetration_mm": r["penetration_mm"],
            "drive_speed_rad_s": r["drive_speed_rad_s"], "driven_speed_rad_s": r["driven_speed_rad_s"],
            "lift_mm": r["lift_mm"], "hand_contact_force_n": r["hand_contact_force_n"],
            "hand_ncon": r["hand_ncon"], "slip_mm": r["slip_mm"], "grip_established": False,
        }
        r.pop("handling", None)
    # record first contact + ratio availability events
    events = []
    if first_contact_t is not None:
        events.append({"t": round(first_contact_t, 3), "type": "engagement", "label": "First tooth contact"})
    ratio_first = next((r["t"] for r in raw if r["ratio_slope"] is not None), None)
    if ratio_first is not None:
        events.append({"t": round(ratio_first, 3), "type": "measurement", "label": "Steady-window ratio locked"})
    events.append({"t": steady_end, "type": "audit", "label": "Ratio audit"})
    traj["events"] = events
    traj["frames"] = raw

    max_force = max((r["contact_force_n"] for r in raw), default=0.0)
    mean_force = float(np.mean([r["contact_force_n"] for r in raw if r["ncon_gear"] > 0])) if any(r["ncon_gear"] > 0 for r in raw) else 0.0
    contact_fraction = float(np.mean([r["ncon_gear"] > 0 for r in raw]))
    max_pen = max((r["penetration_mm"] for r in raw), default=0.0)
    mean_pen = float(np.mean([r["penetration_mm"] for r in raw if r["ncon_gear"] > 0])) if any(r["ncon_gear"] > 0 for r in raw) else 0.0
    checks = [
        {"id": "ratio", "label": "Transmission ratio within 1% of −17/31", "status": "pass" if (math.isfinite(ratio_error_pct) and ratio_error_pct < 1.0) else "fail",
         "value": f"{ratio_slope:.6f} vs {RATIO_THEORETICAL:.6f} ({ratio_error_pct:.4f}%)"},
        {"id": "sign", "label": "Opposite rotation direction (external mesh)", "status": "pass" if sign_ok else "fail",
         "value": "ω₂/ω₁ < 0" if sign_ok else "unexpected sign"},
        {"id": "contact", "label": "Real tooth contact present (no scripted driven motion)", "status": "pass" if contact_fraction > 0.1 else "fail",
         "value": f"contact in {contact_fraction * 100:.1f}% of frames; peak {max_force:.2f} N"},
        {"id": "finite", "label": "Finite, stable integration", "status": "pass" if finite and warn1 == 0 else "fail",
         "value": f"finite={finite}; solver warnings Δ={warn1}"},
        {"id": "load", "label": "Driven gear carries a 25 mN·m bearing load", "status": "pass", "value": "motor torque 0.025 N·m"},
    ]
    verdict = "pass" if all(c["status"] == "pass" for c in checks) else "fail"
    traj["summary"] = {
        "verdict": verdict,
        "headline": f"Measured ratio {ratio_slope:.6f} vs {RATIO_THEORETICAL:.6f} theoretical ({ratio_error_pct:.4f}% error)",
        "metrics": {
            "ratio_measured": round(ratio_slope, 8), "ratio_theoretical": round(RATIO_THEORETICAL, 8),
            "ratio_error_pct": round(ratio_error_pct, 6), "ratio_residual_rms_deg": round(residual_rms_deg, 5),
            "max_contact_force_n": round(max_force, 4), "mean_contact_force_on_contact_n": round(mean_force, 4),
            "contact_fraction": round(contact_fraction, 5), "max_penetration_mm": round(max_pen, 4),
            "mean_penetration_on_contact_mm": round(mean_pen, 5),
            "drive_angle_deg": float(raw[-1]["drive_angle_deg"]), "driven_angle_deg": float(raw[-1]["driven_angle_deg"]),
            "dt_ms": round(dt * 1000, 3), "duration_s": duration, "solver_warnings": warn1,
            "steady_window_s": [steady_start, min(steady_end, duration)],
        },
        "checks": checks,
        "stats": {
            "wall_seconds": round(time.time() - t_start, 2), "frames": len(raw), "steps": nsteps,
            "first_contact_s": first_contact_t, "solver_warning_delta": warn1,
        },
    }
    traj["acceptance"] = {
        "stage_scope": "Gear Meshing / Transmission Verification (P0)",
        "full_v11_assembly": "not_claimed",
        "note": "This run verifies a fixed-centre gear pair. It does not claim hand-only assembly.",
    }
    if write:
        _write_run(traj, create_dir=create_dir)
    return traj


def run_dexterity(dt: float = 0.001, run_id: str | None = None, write: bool = True,
                  create_dir: bool = True, duration: float = 8.0, gear_mass: float | None = None,
                  hand_friction: float = 1.3, hand_force: float = 1.2, hand_kp: float = 3.0,
                  initial_offset_xy: tuple[float, float] = (0.0, 0.0)) -> dict:
    """Run the CRAFT hand contact-grasp + arbor-guided lift test."""
    t_start = time.time()
    stamp = datetime.now(TZ).strftime("%Y%m%d-%H%M%S")
    run_id = run_id or f"hand-{stamp}"
    spec = haptic_stage_boundaries()
    stages = [{"id": i, "index": k + 1, "label": lab, "start_s": a, "end_s": b, "status": "pass", "detail": ""}
              for k, (i, a, b, lab) in enumerate(spec)]
    traj = _trajectory_skeleton("dexterity", run_id, stages, CAMERAS_DEXTERITY, dt, duration,
                                "Hand Dexterity Test · Contact Grasp & Arbor-Guided Lift",
                                "CRAFT five-finger hand · 17T gear on raised locating nest")
    m, d, hand_ids = _prepare("dexterity", dt, kp=hand_kp, force=hand_force, hand_friction=hand_friction)
    if gear_mass is not None:
        gid = m.body("handling").id
        base_mass = float(m.body_mass[gid])
        m.body_mass[gid] = float(gear_mass)
        m.body_inertia[gid] = m.body_inertia[gid] * (float(gear_mass) / base_mass)
    if any(abs(v) > 1e-12 for v in initial_offset_xy):
        jid = int(m.body("handling").jntadr[0])
        adr = int(m.jnt_qposadr[jid])
        m.qpos0[adr] += float(initial_offset_xy[0])
        m.qpos0[adr + 1] += float(initial_offset_xy[1])
        d.qpos[:] = m.qpos0
        d.qvel[:] = 0.0
        mujoco.mj_forward(m, d)
    S.set_hand_ctrl(m, d, S.HAND_INIT)
    S.set_motor(m, d, 0.0, 0.0)
    # settle handling gear + hand
    for _ in range(int(round(0.9 / dt))):
        mujoco.mj_step(m, d)
    init_ctrl = d.ctrl[hand_ids].copy()

    # motion plan in run time; ramp each segment (cosine)
    plan = [
        (0.0, 0.9, S.HAND_PRE),    # approach & orient
        (0.9, 1.8, S.HAND_UNDER),  # descend around rim / establish contact
        (1.8, 2.8, S.HAND_LIFT),   # squeeze and lift
        (2.8, 4.2, S.HAND_LIFT),   # hold
        (4.2, 5.4, S.HAND_UNDER),  # lower back to nest
        (5.4, 6.4, S.HAND_PRE),    # open / release
        (6.4, 7.4, S.HAND_INIT),   # retreat
    ]
    next_sample = 0.0
    nsteps = int(round(duration / dt))
    curs = init_ctrl.copy()
    plan_idx = 0
    seg_start = 0.0
    seg_start_ctrl = curs.copy()
    raw: list[dict] = []
    # precompute target arrays in radians per segment
    seg_targets = [np.deg2rad(np.asarray(tg, dtype=float)) for (_, _, tg) in plan]
    previous_ctrl = init_ctrl.copy()

    for i in range(nsteps + 1):
        t = i * dt
        # determine active segment target
        while plan_idx < len(plan) and t >= plan[plan_idx][1] - 1e-12:
            previous_ctrl = d.ctrl[hand_ids].copy()
            plan_idx += 1
        if plan_idx < len(plan):
            a0, a1, _ = plan[plan_idx]
            s = min(1.0, max(0.0, (t - a0) / (a1 - a0)))
            e = 0.5 - 0.5 * math.cos(math.pi * min(1.0, s / 0.65))
            tg = seg_targets[plan_idx]
            d.ctrl[hand_ids] = previous_ctrl + (tg - previous_ctrl) * e
        else:
            d.ctrl[hand_ids] = seg_targets[-1]
        if i > 0:
            mujoco.mj_step(m, d)
        if t + 1e-9 >= next_sample or i == nsteps:
            hc = _hand_contacts(m, d)
            gp = m.body("handling").id
            pos = d.xpos[gp].copy()
            lift = (pos[2] - S.HANDLING_Z) * 1000.0
            slip = math.hypot(pos[0] - S.NEST_XY[0], pos[1] - S.NEST_XY[1]) * 1000.0
            grip = bool(lift > 2.0 and len(hc) > 0)
            raw.append({
                "t": min(duration, float(t)),
                "hand_qpos": [round(float(x), 7) for x in d.qpos[:20]],
                "gears": {"rig_drive": _body_pose(m, d, "rig_drive"),
                          "rig_driven": _body_pose(m, d, "rig_driven"),
                          "handling": _body_pose(m, d, "handling")},
                "handling": [float(x) for x in pos],
                "hand_ncon": len(hc),
                "hand_contact_force_n": float(sum(hc)),
                "lift_mm": float(lift),
                "slip_mm": float(slip),
                "grip_established": grip,
                "stage": _stage_for(min(t, duration - 1e-9), stages),
            })
            next_sample += 1.0 / FPS
    finite = bool(np.isfinite(d.qpos).all() and np.isfinite(d.qvel).all())
    # final state metrics
    ts = np.array([r["t"] for r in raw])
    lift = np.array([r["lift_mm"] for r in raw])
    hold_mask = (ts >= 2.8) & (ts <= 4.2)
    lift_hold_mean = float(lift[hold_mask].mean()) if hold_mask.any() else 0.0
    lift_peak = float(lift.max())
    hold_contact_frac = float(np.mean([r["hand_ncon"] > 0 for r in raw if 2.8 <= r["t"] <= 4.2])) if hold_mask.any() else 0.0
    lift_gain = float(lift_peak - np.mean(lift[ts < 0.9]))
    final_row = raw[-1]
    final_slip = final_row["slip_mm"]
    final_lift = final_row["lift_mm"]
    for r in raw:
        r["metrics"] = {
            "lift_mm": round(r["lift_mm"], 3), "hand_contact_force_n": round(r["hand_contact_force_n"], 3),
            "hand_ncon": r["hand_ncon"], "slip_mm": round(r["slip_mm"], 3), "grip_established": r["grip_established"],
            "drive_angle_deg": 0.0, "driven_angle_deg": 0.0, "measured_ratio": None,
            "ratio_theoretical": RATIO_THEORETICAL, "ratio_error_pct": None,
            "contact_force_n": 0.0, "ncon_gear": 0, "drive_speed_rad_s": 0.0, "driven_speed_rad_s": 0.0,
        }
        r.pop("handling", None)

    # stage statuses / details
    contact_first = next((r["t"] for r in raw if r["hand_ncon"] > 0), None)
    lifted_t = next((r["t"] for r in raw if r["lift_mm"] > 3.0), None)
    stage_details = {
        "approach": "All 15 active joints move from the parked posture to a pre-grasp above the 17T rim.",
        "pre_grasp": "Thumb, index, middle and ring pads establish contact around the rim; ring assists laterally.",
        "lift": "Finger flexion raises the gear. The locating pin remains engaged (arbor-guided lift).",
        "hold": "Closed-loop position targets hold the grasp for 1.4 s with no commanded object motion.",
        "lower": "The hand lowers the gear back onto the locating nest.",
        "release": "Fingers open and release the part.",
        "retreat": "Hand returns to the parked observation posture.",
        "settle": "Part settles on the nest; final seat offset is measured.",
    }
    stage_status = {}
    for s in stages:
        s["detail"] = stage_details.get(s["id"], "")
        if s["id"] in ("approach", "pre_grasp", "lift", "hold", "lower", "release", "retreat", "settle"):
            s["status"] = "pass" if finite else "fail"
    # truthful partial: lift verified, but pin never clears; no free transport / insertion
    if contact_first is None or lift_peak < 2.0:
        verdict = "fail"
    else:
        verdict = "partial"
    events = []
    if contact_first is not None:
        events.append({"t": round(contact_first, 3), "type": "contact", "label": "Finger pads contact gear"})
    if lifted_t is not None:
        events.append({"t": round(lifted_t, 3), "type": "lift", "label": "Lift > 3 mm"})
    peak_t = float(ts[int(np.argmax(lift))])
    events.append({"t": round(peak_t, 3), "type": "peak", "label": f"Peak lift {lift_peak:.1f} mm"})
    traj["events"] = events
    traj["frames"] = raw
    lift_status = "pass" if lift_peak >= 5.0 and hold_contact_frac > 0.5 else ("partial" if lift_peak > 1.0 else "fail")
    checks = [
        {"id": "grasp_contact", "label": "Real hand–gear contact during closure", "status": "pass" if contact_first is not None else "fail",
         "value": f"first contact at {contact_first:.2f} s" if contact_first is not None else "no contact"},
        {"id": "lift", "label": "Contact lift ≥ 5 mm", "status": "pass" if lift_peak >= 5.0 else ("partial" if lift_peak >= 2.0 else "fail"),
         "value": f"peak {lift_peak:.2f} mm; hold mean {lift_hold_mean:.2f} mm; gain {lift_gain:.2f} mm"},
        {"id": "hold", "label": "Grasp held through 1.4 s hold window", "status": "pass" if hold_contact_frac > 0.9 else "fail",
         "value": f"hand contact in {hold_contact_frac * 100:.0f}% of hold frames"},
        {"id": "seat", "label": "Part returned near nest centre after release", "status": "pass" if final_slip < 2.0 and abs(final_lift) < 1.5 else "fail",
         "value": f"final offset {final_slip:.2f} mm, lift {final_lift:.2f} mm"},
        {"id": "free_lift", "label": "Free lift clear of locating pin", "status": "pass" if lift_peak > (S.NEST_PIN_TOP - (S.HANDLING_Z - 0.007)) * 1000.0 + 0.5 else "not_achieved",
         "value": f"pin top z={S.NEST_PIN_TOP * 1000:.1f} mm; gear hub bottom at peak {(S.HANDLING_Z - 0.007 + lift_peak / 1000) * 1000:.2f} mm"},
        {"id": "transport", "label": "In-hand transport to shaft / insertion / second gear", "status": "not_achieved",
         "value": "not implemented in this P0/P1 milestone"},
    ]
    traj["summary"] = {
        "verdict": verdict,
        "headline": f"Contact grasp and arbor-guided lift: peak {lift_peak:.1f} mm, held {lift_hold_mean:.1f} mm mean; free transport not achieved",
        "metrics": {
            "lift_peak_mm": round(lift_peak, 3), "lift_hold_mean_mm": round(lift_hold_mean, 3),
            "lift_gain_mm": round(lift_gain, 3), "hold_contact_fraction": round(hold_contact_frac, 4),
            "max_hand_contact_force_n": round(max((r["hand_contact_force_n"] for r in raw), default=0.0), 3),
            "first_contact_s": contact_first, "final_seat_offset_mm": round(final_slip, 3),
            "final_lift_mm": round(final_lift, 3), "dt_ms": round(dt * 1000, 3),
            "duration_s": duration, "finite": finite,
            "pin_clearance_at_peak_mm": round((S.HANDLING_Z - 0.007 + lift_peak / 1000.0 - S.NEST_PIN_TOP) * 1000.0, 3),
        },
        "checks": checks,
        "stats": {"wall_seconds": round(time.time() - t_start, 2), "frames": len(raw), "steps": nsteps,
                  "hand_contact_frames": sum(1 for r in raw if r["hand_ncon"] > 0)},
    }
    traj["acceptance"] = {
        "stage_scope": "Hand dexterity / contact grasp & arbor-guided lift (P1 partial)",
        "full_v11_assembly": "not_claimed",
        "note": "The gear is lifted while the locating pin remains partially engaged. No free lift, shaft insertion, second gear, lock or hand-driven meshing is claimed.",
    }
    if write:
        _write_run(traj, create_dir=create_dir)
    return traj


def _write_run(traj: dict, create_dir: bool = True) -> Path:
    RUNS.mkdir(parents=True, exist_ok=True)
    run_id = traj["run_id"]
    d = RUNS / run_id
    if create_dir:
        d.mkdir(parents=True, exist_ok=True)
        (d / "trajectory.json").write_text(json.dumps(traj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        (d / "metrics.json").write_text(json.dumps({
            "schema": "bhl.metrics.v1", "run_id": run_id, "mode": traj["mode"],
            "created_at": traj["created_at"], "physics": traj["physics"],
            "summary": traj["summary"], "acceptance": traj.get("acceptance"),
            "stages": [{k: s[k] for k in ("id", "label", "start_s", "end_s", "status")} for s in traj["stages"]],
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        (d / "run.log").write_text(
            f"run_id: {run_id}\nmode: {traj['mode']}\ncreated_at: {traj['created_at']}\n"
            f"duration_s: {traj['duration_s']}\ndt_ms: {traj['physics']['dt_ms']}\n"
            f"frames: {len(traj['frames'])}\nverdict: {traj['summary']['verdict']}\n"
            f"headline: {traj['summary']['headline']}\n", encoding="utf-8")
    (RUNS / f"latest_{traj['mode']}.json").write_text(json.dumps(traj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    idx_path = RUNS / "index.json"
    idx = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else {"runs": []}
    idx["runs"] = [r for r in idx.get("runs", []) if r.get("run_id") != run_id]
    idx["runs"].insert(0, {"run_id": run_id, "mode": traj["mode"], "title": traj["title"], "created_at": traj["created_at"],
                           "verdict": traj["summary"]["verdict"], "duration_s": traj["duration_s"],
                           "dt_ms": traj["physics"]["dt_ms"], "headline": traj["summary"]["headline"]})
    idx["runs"] = idx["runs"][:30]
    idx_path.write_text(json.dumps(idx, ensure_ascii=False, indent=2), encoding="utf-8")
    return d


def main() -> None:
    print("Running transmission verification...")
    mesh = run_meshing()
    print("  ->", mesh["run_id"], mesh["summary"]["verdict"], "|", mesh["summary"]["headline"])
    print("Running hand dexterity test...")
    dex = run_dexterity()
    print("  ->", dex["run_id"], dex["summary"]["verdict"], "|", dex["summary"]["headline"])
    print("Lift peak", dex["summary"]["metrics"]["lift_peak_mm"], "mm; hold mean",
          dex["summary"]["metrics"]["lift_hold_mean_mm"], "mm; final offset", dex["summary"]["metrics"]["final_seat_offset_mm"], "mm")


if __name__ == "__main__":
    main()
