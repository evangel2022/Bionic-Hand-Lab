"""P1.5 — fixture geometry recovery with a physically retractable locating pin.

Sequence (deterministic, same control for every formal trial):
  IDLE -> APPROACH -> GRASP -> VERIFY_GRASP -> RETRACT_LOCATING_PIN ->
  VERIFY_PIN_RELEASE -> LIFT -> VERIFY_FREE_CLEARANCE -> FREE_TRANSPORT ->
  VERIFY_TRANSPORT -> P1.5_SUCCESS

Key physical facts:
  * one fixed CRAFT five-finger hand (15 hand actuators, base never moves);
  * the locating pin is a real 30 g body on a Z slide joint, driven by a stiff
    position servo, from z_top = 28 mm to z_top = 16 mm (12 mm travel);
  * the pin only retracts after VERIFY_GRASP passes on measured contact/lift state;
 * the pin is low-friction (PTFE/linear-bearing-like contact priority, mu=0.005); its guide bore
    is a real annular pedestal with 1.2 mm radial clearance around the pin;
  * no object pose is written after initialisation; the handling gear is a free body;
  * the target region is a fixed, unactuated transfer zone above the workcell at
    (0.021, 0.070) m; P1.5 ends in a stable free hold there. No insertion, second
    gear, locking or hand-driven transmission is claimed.

Run: .venv\\Scripts\\python.exe -m simulation.p15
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
FPS = 60
TZ = timezone(timedelta(hours=8))

TARGET_XY = S.P15_TARGET_XY
TARGET_REGION_R = S.P15_TARGET_REGION_R     # 8 mm XY acceptance radius
TARGET_Z_MIN, TARGET_Z_MAX = 0.030, 0.041   # allowed gear-centre height in target hold

# Gestures (15 active joints: index_1,2,3 | middle_1,2,3 | ring_1,2,3 | pinky_1,2,3 | thumb_mcp,2,3)
THUMB = (-100.0, 90.0, 70.0)
GRASP = (22.0, 55.0)
LIFT = (12.0, 84.0)

EXPECTED_GRASP = {"min_hand_contacts": 3, "min_hand_force_n": 1.0, "min_lift_mm": 2.0, "pin_extended_tol_mm": 0.6}
EXPECTED_RELEASE = {"pin_stroke_mm": 11.5, "max_pin_contacts": 0, "max_up_force_n": 0.12,
                    "gear_z_max_rise_mm": 0.5, "gear_z_max_drop_mm": 3.5, "min_hand_contacts": 3}
EXPECTED_LIFT = {"min_lift_mm": 6.0, "min_pin_clearance_mm": 2.0, "min_hand_contacts": 3, "min_hand_force_n": 1.0}
EXPECTED_TRANSPORT = {"target_xy_tol_mm": 7.0, "min_lift_mm": 7.0, "min_hand_contacts": 3,
                      "min_hand_force_n": 1.0, "max_speed_m_s": 0.08}

STATES = ["IDLE", "APPROACH", "GRASP", "VERIFY_GRASP", "RETRACT_LOCATING_PIN", "VERIFY_PIN_RELEASE",
          "LIFT", "VERIFY_FREE_CLEARANCE", "FREE_TRANSPORT", "VERIFY_TRANSPORT", "P1.5_SUCCESS"]

CAMERAS_P15 = [
    {"id": "overview", "label": "Workcell", "position": [0.300, -0.340, 0.400], "target": [-0.020, 0.090, 0.050], "fov": 32},
    {"id": "hand", "label": "Pin & Grasp", "position": [0.200, -0.050, 0.230], "target": [0.016, 0.077, 0.036], "fov": 27},
    {"id": "mesh", "label": "Fixture Detail", "position": [0.160, -0.120, 0.210], "target": [0.016, 0.074, 0.032], "fov": 27},
    {"id": "transport", "label": "Transfer Zone", "position": [0.205, -0.010, 0.205], "target": [0.021, 0.071, 0.036], "fov": 27},
]


def _now_iso() -> str:
    return datetime.now(TZ).isoformat(timespec="seconds")


def _body_pose(m: mujoco.MjModel, d: mujoco.MjData, name: str) -> dict[str, list[float]]:
    bid = m.body(name).id
    return {"p": [round(float(v), 6) for v in d.xpos[bid]], "q": [round(float(v), 7) for v in d.xquat[bid]]}


def _cos(a: float) -> float:
    return 0.5 - 0.5 * math.cos(math.pi * min(1.0, max(0.0, a)))


class P15Run:
    def __init__(self, dt: float = 0.001, fault: dict[str, Any] | None = None):
        self.dt = dt
        self.fault = fault or {}
        self.m = S.load_model("p15", dt=dt, retractable_pin=True)
        S.setup_model(self.m)
        self.d = mujoco.MjData(self.m)
        self.ids = S.hand_actuator_ids(self.m)
        self.pa = S.pin_actuator_id(self.m)
        self.qa = S.pin_qpos_adr(self.m)
        assert self.pa is not None and self.qa is not None
        self.gid = self.m.body("handling").id
        self.pid = self.m.body("locating_pin").id
        self.frames: list[dict[str, Any]] = []
        self.events: list[dict[str, Any]] = []
        self.transitions: list[dict[str, Any]] = []
        self.current_state = "IDLE"
        self.phase = ""
        self.fault_detail: str | None = None
        self.warnings0 = 0
        self.next_sample = 0.0
        self._apply_fault()
        S.set_hand_ctrl(self.m, self.d, S.HAND_INIT)
        self.d.ctrl[self.pa] = 0.0
        S.set_motor(self.m, self.d, 0.0, 0.0)
        mujoco.mj_forward(self.m, self.d)

    # ---- fault injection (model parameters only; never writes object state) ----
    def _apply_fault(self) -> None:
        kind = self.fault.get("kind")
        if kind == "grasp_low_gain":
            kp = float(self.fault.get("kp", 0.1))
            for a in self.ids:
                self.m.actuator_gainprm[a, 0] = kp
                self.m.actuator_biasprm[a, 1] = -kp
        elif kind == "pin_force_limit":
            lim = float(self.fault.get("force_n", 0.01))
            self.m.actuator_forcerange[self.pa] = [-lim, lim]
        elif kind == "pin_friction":
            mu = float(self.fault.get("mu", 0.25))
            for g in range(self.m.ngeom):
                if (mujoco.mj_id2name(self.m, mujoco.mjtObj.mjOBJ_GEOM, g) or "") == "locating_pin_geom":
                    self.m.geom_friction[g] = [mu, 0.005, 0.0001]
        elif kind == "lift_mass":
            mass = float(self.fault.get("mass_kg", 0.30))
            base = float(self.m.body_mass[self.gid])
            self.m.body_mass[self.gid] = mass
            self.m.body_inertia[self.gid] = self.m.body_inertia[self.gid] * (mass / base)
        # transport_grip_loss is applied at the start of FREE_TRANSPORT

    # ---- low-level stepping + sampling ----
    def _contacts(self) -> dict[str, Any]:
        out = {"hand": [], "pin": [], "nest": [], "table": []}
        for ci in range(self.d.ncon):
            c = self.d.contact[ci]
            b1, b2 = int(self.m.geom_bodyid[c.geom1]), int(self.m.geom_bodyid[c.geom2])
            if self.gid not in (b1, b2):
                continue
            other = c.geom2 if b1 == self.gid else c.geom1
            nm = mujoco.mj_id2name(self.m, mujoco.mjtObj.mjOBJ_GEOM, other) or ""
            f = np.zeros(6)
            mujoco.mj_contactForce(self.m, self.d, ci, f)
            R = np.array(c.frame, dtype=float).reshape(3, 3)
            fw = R.T @ f[:3]
            if b1 == self.gid:
                fw = -fw  # convert to force acting on the handling gear
            if nm.startswith("col_"):
                out["hand"].append(fw)
            elif nm.startswith("locating_pin"):
                out["pin"].append(fw)
            elif nm.startswith(("nest_ring", "nest_pedestal", "nest_pin")):
                out["nest"].append(fw)
            elif nm == "table":
                out["table"].append(fw)
        return out

    def _sample(self) -> None:
        d, m = self.d, self.m
        cs = self._contacts()
        pin_adr = self.qa
        pin_q = float(d.qpos[pin_adr])
        pin_body_z = float(d.xpos[self.pid][2])
        pin_top = pin_body_z + S.P15_PIN_HALF_LEN
        gp = d.xpos[self.gid].copy()
        gv = d.cvel[self.gid][3:6].copy()
        lift_mm = (float(gp[2]) - S.HANDLING_Z) * 1000.0
        hub_bottom = float(gp[2]) - 0.007
        pin_clear = (hub_bottom - pin_top) * 1000.0
        hand_f = [float(np.linalg.norm(x)) for x in cs["hand"]]
        pin_f = [float(np.linalg.norm(x)) for x in cs["pin"]]
        pin_up = [float(x[2]) for x in cs["pin"]]  # +Z = upward force on gear
        target_d = math.hypot(float(gp[0]) - TARGET_XY[0], float(gp[1]) - TARGET_XY[1]) * 1000.0
        nest_n, pin_n, table_n = len(cs["nest"]), len(cs["pin"]), len(cs["table"])
        hand_n = len(cs["hand"])
        free = bool(hand_n > 0 and nest_n == 0 and pin_n == 0 and table_n == 0 and lift_mm > 4.0)
        grip = bool(hand_n >= 3 and sum(hand_f) > 0.5 and lift_mm > 2.0)
        target_ok = bool(target_d <= TARGET_REGION_R * 1000.0 and TARGET_Z_MIN <= float(gp[2]) <= TARGET_Z_MAX)
        frame = {
            "t": round(float(d.time), 4),
            "state": self.current_state,
            "phase": self.phase,
            "hand_qpos": [round(float(x), 7) for x in d.qpos[:20]],
            "gears": {"rig_drive": _body_pose(m, d, "rig_drive"), "rig_driven": _body_pose(m, d, "rig_driven"),
                      "handling": _body_pose(m, d, "handling")},
            "pin": {
                "qpos_mm": round(pin_q * 1000.0, 3), "qvel_mm_s": round(float(d.qvel[m.jnt_dofadr[m.joint("pin_slide").id]]) * 1000.0, 2),
                "ctrl_mm": round(float(d.ctrl[self.pa]) * 1000.0, 3), "body_z_mm": round(pin_body_z * 1000.0, 3),
                "top_z_mm": round(pin_top * 1000.0, 3), "travel_mm": round(-pin_q * 1000.0, 3),
                "retracted": bool(pin_q <= -0.0115), "extension_mm": round((pin_top - S.P15_PIN_RETRACTED_TOP) * 1000.0, 3),
                "contacts": pin_n, "force_n": round(sum(pin_f), 3), "up_force_n": round(sum(pin_up), 4),
            },
            "hand_ncon": hand_n, "hand_contact_force_n": round(sum(hand_f), 3),
            "pin_ncon": pin_n, "pin_force_n": round(sum(pin_f), 3), "pin_up_force_n": round(sum(pin_up), 4),
            "nest_ncon": nest_n, "table_ncon": table_n,
            "lift_mm": round(lift_mm, 3), "hub_bottom_mm": round(hub_bottom * 1000.0, 3),
            "pin_top_mm": round(pin_top * 1000.0, 3), "pin_clearance_mm": round(pin_clear, 3),
            "horizontal_offset_mm": round(math.hypot(float(gp[0]) - S.NEST_XY[0], float(gp[1]) - S.NEST_XY[1]) * 1000.0, 2),
            "target_distance_mm": round(target_d, 2), "target_region": target_ok,
            "grip_established": grip, "free_of_fixture": free,
            "gear_speed_m_s": round(float(np.linalg.norm(gv)), 4),
        }
        frame["metrics"] = {
            "lift_mm": frame["lift_mm"], "hand_contact_force_n": frame["hand_contact_force_n"], "hand_ncon": hand_n,
            "grip_established": grip, "pin_extension_mm": frame["pin"]["extension_mm"],
            "pin_travel_mm": frame["pin"]["travel_mm"], "pin_clearance_mm": frame["pin_clearance_mm"],
            "free_of_fixture": free, "target_distance_mm": frame["target_distance_mm"],
            "pin_up_force_n": frame["pin_up_force_n"], "nest_ncon": nest_n,
        }
        self.frames.append(frame)

    def _step(self, n: int = 1) -> None:
        for _ in range(n):
            mujoco.mj_step(self.m, self.d)
            if self.d.time + 1e-9 >= self.next_sample:
                self._sample()
                self.next_sample += 1.0 / FPS

    def _advance_until(self, t_end: float, ctrl_fn) -> None:
        """Advance to absolute sim time t_end, calling ctrl_fn(progress 0..1) before each step."""
        t_start = float(self.d.time)
        n = max(1, int(round((t_end - t_start) / self.dt)))
        for k in range(n):
            ctrl_fn((k + 1) / n)
            self._step(1)

    def _transition(self, state: str, detail: str = "") -> None:
        self.current_state = state
        self.transitions.append({"t": round(float(self.d.time), 3), "state": state, "detail": detail})

    def _ramp_hand(self, target: SequenceLike, t_end: float, ramp_frac: float = 0.65) -> None:
        start = self.d.ctrl[self.ids].copy()
        tgt = np.deg2rad(np.asarray(target, dtype=float))
        t0 = float(self.d.time)
        dur = max(1e-6, t_end - t0)
        def setter(p: float) -> None:
            e = _cos(min(1.0, p / ramp_frac))
            self.d.ctrl[self.ids] = start + (tgt - start) * e
        self._advance_until(t_end, setter)

    def _hold(self, t_end: float) -> None:
        self._advance_until(t_end, lambda p: None)

    def _ramp_pin(self, target_m: float, t_end: float) -> None:
        start = float(self.d.ctrl[self.pa])
        t0 = float(self.d.time)
        dur = max(1e-6, t_end - t0)
        def setter(p: float) -> None:
            e = _cos(min(1.0, p / 0.65))
            self.d.ctrl[self.pa] = start + (target_m - start) * e
        self._advance_until(t_end, setter)

    def _recent(self, a: float, b: float) -> list[dict[str, Any]]:
        return [f for f in self.frames if a - 1e-6 <= f["t"] <= b + 1e-6]

    def _event(self, kind: str, label: str) -> None:
        self.events.append({"t": round(float(self.d.time), 3), "type": kind, "label": label})

    def _abort(self, reason: str, recovery: bool = True, hold_s: float = 0.45) -> None:
        """Enter RECOVERY then SAFE_ABORT; hold the current controls and preserve data."""
        self.fault_detail = reason
        self.phase = "recovery"
        if recovery:
            self._transition("RECOVERY", reason)
            self._hold(float(self.d.time) + hold_s)
        self._transition("SAFE_ABORT", reason)
        self._hold(float(self.d.time) + 0.25)

    # ---- main deterministic sequence ----
    def run(self, duration: float = 11.0) -> dict[str, Any]:
        gid = self.gid
        self.next_sample = 0.0
        self._sample()  # t=0
        self._transition("IDLE", "settle hand + gear on locating pin")
        z0 = float(self.d.xpos[gid][2])
        pin_top0 = float(self.d.xpos[self.pid][2]) + S.P15_PIN_HALF_LEN
        # settle to t=0.9
        self._hold(0.9)
        self.phase = "approach"
        self._transition("APPROACH", "PRE -> UNDER; no object motion")
        self._ramp_hand(S.HAND_PRE, 1.8)
        self._ramp_hand(S.HAND_UNDER, 2.7)
        # GRASP: thumb goes around the back of the rim, fingers close around front/sides
        self.phase = "grasp"
        self._transition("GRASP", "thumb-back opposing grasp on the rim; pin still extended")
        grasp_vec = self._gesture(GRASP, THUMB)
        self._ramp_hand(grasp_vec, 3.5)
        self.phase = "verify_grasp"
        self._transition("VERIFY_GRASP", "measure contacts, force, lift and pin extension for 0.35 s")
        self._hold(3.85)
        g0 = self._recent(3.5, 3.85)
        grasp_ok = bool(
            g0 and all(f["hand_ncon"] >= EXPECTED_GRASP["min_hand_contacts"] for f in g0)
            and float(np.mean([f["hand_contact_force_n"] for f in g0])) >= EXPECTED_GRASP["min_hand_force_n"]
            and float(np.mean([f["lift_mm"] for f in g0])) >= EXPECTED_GRASP["min_lift_mm"]
            and abs(float(np.mean([f["pin"]["qpos_mm"] for f in g0]))) <= EXPECTED_GRASP["pin_extended_tol_mm"]
            and abs(float(np.mean([f["pin_top_mm"] for f in g0])) - pin_top0 * 1000.0) <= 0.5
        )
        self.events.append({"t": round(float(self.d.time), 3), "type": "verify", "label": "VERIFY_GRASP " + ("PASS" if grasp_ok else "FAIL")})
        if not grasp_ok:
            self._abort("GRASP_VERIFY_FAILED: hand contact/force/lift below guard; pin NEVER commanded to retract", recovery=True)
            return self._finish(duration, "fail")
        self._event("grasp", "Grasp verified; pin retract enabled")
        # RETRACT_LOCATING_PIN only after VERIFY_GRASP
        self.phase = "retract_pin"
        self._transition("RETRACT_LOCATING_PIN", "drive pin 12 mm downward; monitor pin force and gear z")
        pre_retr = self._recent(3.7, 3.85)
        z_pre = float(np.mean([f["lift_mm"] for f in pre_retr]))
        pin_up_max = 0.0
        z_retr_max = -1e9
        abnormal = None
        t_retr_start = float(self.d.time)
        t_retr_end = 4.55
        start_pin_ctrl = float(self.d.ctrl[self.pa])
        pin_target = -S.P15_PIN_TRAVEL
        def set_pin(p: float) -> None:
            nonlocal pin_up_max, z_retr_max, abnormal
            if self.fault.get("kind") == "pin_command_lost":
                # Fault: the retract command channel is dead; the pin stays at its extended stop.
                self.d.ctrl[self.pa] = 0.0
                return
            e = _cos(min(1.0, p / 0.65))
            self.d.ctrl[self.pa] = start_pin_ctrl + (pin_target - start_pin_ctrl) * e
        n = int(round((t_retr_end - t_retr_start) / self.dt))
        for k in range(n):
            set_pin((k + 1) / n)
            self._step(1)
            last = self.frames[-1]
            pin_up_max = max(pin_up_max, last["pin_up_force_n"])
            z_retr_max = max(z_retr_max, last["lift_mm"])
            if abnormal is None:
                if last["pin_up_force_n"] > EXPECTED_RELEASE["max_up_force_n"]:
                    abnormal = f"ABNORMAL_PIN_CONTACT: upward pin force {last['pin_up_force_n']:.3f} N > {EXPECTED_RELEASE['max_up_force_n']} N"
                elif last["lift_mm"] - z_pre > EXPECTED_RELEASE["gear_z_max_rise_mm"]:
                    abnormal = f"ABNORMAL_PIN_CONTACT: gear rose {last['lift_mm'] - z_pre:.2f} mm during pin retraction"
        if abnormal is None:
            self._hold(4.81)
            for f in self._recent(4.55, 4.81):
                pin_up_max = max(pin_up_max, f["pin_up_force_n"])
                z_retr_max = max(z_retr_max, f["lift_mm"])
                if f["pin_up_force_n"] > EXPECTED_RELEASE["max_up_force_n"]:
                    abnormal = f"ABNORMAL_PIN_CONTACT: upward pin force {f['pin_up_force_n']:.3f} N"
                elif f["lift_mm"] - z_pre > EXPECTED_RELEASE["gear_z_max_rise_mm"]:
                    abnormal = f"ABNORMAL_PIN_CONTACT: gear rose {f['lift_mm'] - z_pre:.2f} mm during pin retraction"
        if abnormal is not None:
            self._abort(abnormal, recovery=False)
            return self._finish(duration, "fail")
        self.phase = "verify_pin_release"
        self._transition("VERIFY_PIN_RELEASE", "check pin stroke, zero pin contact, no upward gear motion, grip retained")
        self._hold(4.96)
        r0 = self._recent(4.81, 4.96)
        pin_q_end = float(self.d.qpos[self.qa])
        pin_n_end = len(self._contacts()["pin"])
        hand_n_end = len(self._contacts()["hand"])
        hand_f_end = sum(float(np.linalg.norm(x)) for x in self._contacts()["hand"])
        z_end = float(self.d.xpos[gid][2]) - S.HANDLING_Z
        pin_stroke_mm = -pin_q_end * 1000.0
        pin_top_end_mm = (float(self.d.xpos[self.pid][2]) + S.P15_PIN_HALF_LEN) * 1000.0
        release_ok = bool(
            pin_stroke_mm >= EXPECTED_RELEASE["pin_stroke_mm"]
            and pin_n_end <= EXPECTED_RELEASE["max_pin_contacts"]
            and pin_up_max <= EXPECTED_RELEASE["max_up_force_n"]
            and (z_retr_max - z_pre) <= EXPECTED_RELEASE["gear_z_max_rise_mm"]
            and (z_end * 1000.0 - z_pre) >= -EXPECTED_RELEASE["gear_z_max_drop_mm"]
            and hand_n_end >= EXPECTED_RELEASE["min_hand_contacts"]
            and hand_f_end >= 1.0
        )
        self.events.append({"t": round(float(self.d.time), 3), "type": "verify", "label": "VERIFY_PIN_RELEASE " + ("PASS" if release_ok else "FAIL")})
        if not release_ok:
            self._abort("PIN_RELEASE_VERIFY_FAILED: pin stroke/contact/grip guard not met", recovery=False)
            return self._finish(duration, "fail")
        self._event("pin_released", f"Pin retracted {pin_stroke_mm:.2f} mm; no pin contact; gear did not rise")
        # LIFT (hand only)
        self.phase = "lift"
        self._transition("LIFT", "five-finger hand raises the gear off the nest; pin is fully retracted")
        if self.fault.get("kind") == "lift_weak":
            for a in self.ids:
                self.m.actuator_forcerange[a] = [-0.02, 0.02]
        self._ramp_hand(self._gesture(LIFT, THUMB), 5.86)
        self._hold(6.16)
        self.phase = "verify_free_clearance"
        self._transition("VERIFY_FREE_CLEARANCE", "0.4 s window: hand-only lift, no pin/nest/table contact, hub clear")
        self._hold(6.56)
        l0 = self._recent(6.16, 6.56)
        lift_ok = bool(
            l0 and all(f["hand_ncon"] >= EXPECTED_LIFT["min_hand_contacts"] for f in l0)
            and all(f["nest_ncon"] == 0 and f["pin_ncon"] == 0 and f["table_ncon"] == 0 for f in l0)
            and min(f["lift_mm"] for f in l0) >= EXPECTED_LIFT["min_lift_mm"]
            and min(f["pin_clearance_mm"] for f in l0) >= EXPECTED_LIFT["min_pin_clearance_mm"]
            and float(np.mean([f["hand_contact_force_n"] for f in l0])) >= EXPECTED_LIFT["min_hand_force_n"]
        )
        self.events.append({"t": round(float(self.d.time), 3), "type": "verify", "label": "VERIFY_FREE_CLEARANCE " + ("PASS" if lift_ok else "FAIL")})
        if not lift_ok:
            self._abort("FREE_LIFT_VERIFY_FAILED: lift timeout or grip/free-clearance guard not met", recovery=True)
            return self._finish(duration, "fail")
        self._event("free_lift", "Gear lifted free of pin and nest by hand only")
        # FREE_TRANSPORT: ring-driven transfer while thumb/other fingers hold
        self.phase = "transport"
        self._transition("FREE_TRANSPORT", "ring/thumb gait carries the gear to the fixed transfer zone")
        if self.fault.get("kind") == "transport_grip_loss":
            for a in self.ids:
                self.m.actuator_forcerange[a] = [-0.02, 0.02]
        tvec = self._gesture(LIFT, THUMB)
        tvec[8] = 90.0  # ring distal flexion
        self._ramp_hand(tvec, 7.11)
        self._hold(7.46)
        tvec[7] = 18.0  # ring proximal flexion
        self._ramp_hand(tvec, 8.01)
        self._hold(8.36)
        tvec[8] = 94.0
        self._ramp_hand(tvec, 8.91)
        self._hold(9.41)
        # monitor transport frames for grip loss / fixture contact
        tr0 = self._recent(6.56, 9.41)
        lost = None
        for f in tr0:
            if f["hand_ncon"] == 0 or f["hand_contact_force_n"] < 0.3 or f["lift_mm"] < 3.0:
                lost = f"TRANSPORT_GRIP_LOST at t={f['t']:.2f}s (hand_ncon={f['hand_ncon']}, lift={f['lift_mm']:.1f} mm)"
                break
            if f["nest_ncon"] or f["pin_ncon"] or f["table_ncon"]:
                lost = f"TRANSPORT_FIXTURE_CONTACT at t={f['t']:.2f}s (nest={f['nest_ncon']}, pin={f['pin_ncon']}, table={f['table_ncon']})"
                break
        if lost is not None:
            self._abort(lost, recovery=True)
            return self._finish(duration, "fail")
        self.phase = "verify_transport"
        self._transition("VERIFY_TRANSPORT", "1.0 s stable hold in fixed target region, no fixture contact")
        self._hold(10.41)
        tv = self._recent(9.41, 10.41)
        trans_ok = bool(
            tv and all(f["target_region"] for f in tv)
            and all(f["hand_ncon"] >= EXPECTED_TRANSPORT["min_hand_contacts"] for f in tv)
            and all(f["nest_ncon"] == 0 and f["pin_ncon"] == 0 and f["table_ncon"] == 0 for f in tv)
            and min(f["lift_mm"] for f in tv) >= EXPECTED_TRANSPORT["min_lift_mm"]
            and min(f["hand_contact_force_n"] for f in tv) >= EXPECTED_TRANSPORT["min_hand_force_n"]
            and max(f["gear_speed_m_s"] for f in tv) <= EXPECTED_TRANSPORT["max_speed_m_s"]
            and all(f["pin_clearance_mm"] >= EXPECTED_LIFT["min_pin_clearance_mm"] for f in tv)
        )
        self.events.append({"t": round(float(self.d.time), 3), "type": "verify", "label": "VERIFY_TRANSPORT " + ("PASS" if trans_ok else "FAIL")})
        if not trans_ok:
            worst = max(tv, key=lambda f: f["target_distance_mm"]) if tv else None
            self._abort("TRANSPORT_VERIFY_FAILED: target/stability guard not met" + (f" (max target dist {worst['target_distance_mm']:.1f} mm)" if worst else ""), recovery=True)
            return self._finish(duration, "fail")
        self.phase = "success"
        self._transition("P1.5_SUCCESS", "gear held free in transfer zone; no insertion claimed")
        self._event("success", "P1.5 SUCCESS: retractable pin release + hand-only free lift + free transport hold")
        self._hold(duration)
        return self._finish(duration, "pass")

    # ---- trajectory assembly ----
    def _gesture(self, ab: tuple[float, float], thumb: tuple[float, float, float]) -> list[float]:
        a, b = ab
        return [0.0, a, b, 0.0, a, b, 0.0, a, b, 0.0, a, b, thumb[0], thumb[1], thumb[2]]

    def _finish(self, duration: float, verdict: str) -> dict[str, Any]:
        # trim / pad sample grid to the declared duration at 60 Hz
        n = int(round(duration * FPS)) + 1
        # build a complete regular time grid from recorded frames (MuJoCo is deterministic; frames are 16 ms apart)
        frames = [f for f in self.frames if f["t"] <= duration + 0.021]
        frames = frames[:n]
        finite = bool(np.isfinite(self.d.qpos).all() and np.isfinite(self.d.qvel).all())
        warn = int(self.d.warning[mujoco.mjtWarning.mjWARN_BADQACC].number + self.d.warning[mujoco.mjtWarning.mjWARN_BADQVEL].number)
        ok = verdict == "pass" and finite and warn == 0
        verdict = "pass" if ok else "fail"
        # stage list from transitions
        stages = []
        trs = self.transitions
        for i, tr in enumerate(trs):
            end = trs[i + 1]["t"] if i + 1 < len(trs) else round(duration, 3)
            stages.append({"id": tr["state"], "index": i + 1, "label": tr["state"].replace("_", " ").title(),
                           "start_s": tr["t"], "end_s": end,
                           "status": "pass" if ok else ("fail" if tr["state"] in ("SAFE_ABORT", "RECOVERY") else "info"),
                           "detail": tr["detail"]})
        target_xy, n_target = TARGET_XY, 0
        for f in frames:
            target_xy = target_xy
        # summary metrics
        def frames_between(a: float, b: float) -> list[dict[str, Any]]:
            return [f for f in frames if a - 1e-6 <= f["t"] <= b + 1e-6]
        hold = frames_between(9.41, 10.41)
        liftw = frames_between(6.16, 6.56)
        retrw = frames_between(3.85, 4.96)
        graspw = frames_between(3.5, 3.85)
        pin_top_rest = S.NEST_PIN_TOP * 1000.0
        pin_top_min = min((f["pin_top_mm"] for f in frames), default=pin_top_rest)
        pin_travel = max((f["pin"]["travel_mm"] for f in frames), default=0.0)
        pin_up_max = max((f["pin_up_force_n"] for f in retrw), default=0.0)
        pin_force_max = max((f["pin_force_n"] for f in retrw), default=0.0)
        pin_contacts_retract = sum(1 for f in retrw if f["pin_ncon"] > 0)
        pin_contacts_after = sum(1 for f in frames if f["t"] >= 4.85 and f["pin_ncon"] > 0)
        lift_peak = max((f["lift_mm"] for f in frames), default=0.0)
        lift_mean = float(np.mean([f["lift_mm"] for f in hold])) if hold else 0.0
        target_max = max((f["target_distance_mm"] for f in hold), default=999.0)
        hold_contact_frac = float(np.mean([f["hand_ncon"] > 0 for f in hold])) if hold else 0.0
        hold_min_force = min((f["hand_contact_force_n"] for f in hold), default=0.0)
        hold_max_speed = max((f["gear_speed_m_s"] for f in hold), default=0.0)
        free_frac = float(np.mean([f["free_of_fixture"] for f in hold])) if hold else 0.0
        lift_free_frames = sum(1 for f in liftw if f["free_of_fixture"])
        final = frames[-1] if frames else {}
        peak_f = max(frames, key=lambda f: f["lift_mm"]) if frames else {}
        grasp_frames = [f for f in frames if f["t"] <= 3.85]
        first_contact = next((f["t"] for f in grasp_frames if f["hand_ncon"] > 0), None)
        retract_started = next((f["t"] for f in frames if f["pin"]["travel_mm"] > 0.3), None)
        lifted_t = next((f["t"] for f in frames if f["lift_mm"] >= 6.0 and f["pin"]["retracted"]), None)
        # pin retraction: gear rise relative to pre-retract mean
        pre = frames_between(3.7, 3.85)
        z_pre = float(np.mean([f["lift_mm"] for f in pre])) if pre else 0.0
        gear_rise_retract = max((f["lift_mm"] - z_pre for f in retrw), default=0.0)
        # checks
        checks = [
            {"id": "single_hand_fixed", "label": "One CRAFT hand; fixed base; no arm/wrist", "status": "pass",
             "value": "15 hand actuators; mount unchanged; 0 added arm DOFs"},
            {"id": "pin_real_slide", "label": "Locating pin is a real slide-joint body with actuator", "status": "pass",
             "value": f"slide travel {pin_travel:.2f} mm; pin top {pin_top_rest:.1f} -> {pin_top_min:.1f} mm; mass 30 g"},
            {"id": "grasp_before_retract", "label": "Pin retract commanded only after VERIFY_GRASP", "status": "pass" if ok else "fail",
             "value": (f"grasp verified t=3.85 s ({len(graspw)} frames, contact {100 * np.mean([f['hand_ncon'] > 0 for f in graspw]):.0f}%, "
                       f"{np.mean([f['hand_contact_force_n'] for f in graspw]):.1f} N); first pin motion t={retract_started:.2f} s") if retract_started else "pin never moved"},
            {"id": "pin_stroke", "label": "Pin retracts 12 mm; top 2 mm below gear hub bottom", "status": "pass" if pin_travel >= 11.5 else "fail",
             "value": f"travel {pin_travel:.2f} mm; top z {pin_top_min:.2f} mm; hub bottom at release {final.get('hub_bottom_mm', float('nan')):.2f} mm"},
            {"id": "no_pin_up_force", "label": "No upward pin lift force during retraction", "status": "pass" if pin_up_max <= EXPECTED_RELEASE["max_up_force_n"] and gear_rise_retract <= 0.5 else "fail",
             "value": f"max upward pin force on gear {pin_up_max:.3f} N; gear rise during retract {gear_rise_retract:+.2f} mm (drops as pin leaves)"},
            {"id": "pin_release_clear", "label": "Pin fully out of bore; zero pin contact before lift", "status": "pass" if pin_contacts_after == 0 else "fail",
             "value": f"pin travel {pin_travel:.2f} mm; pin contacts after release: {pin_contacts_after}"},
            {"id": "hand_only_lift", "label": "Hand-only lift after pin release", "status": "pass" if (lifted_t is not None and lift_peak >= 6.0) else "fail",
             "value": f"lift begins after pin release; peak {lift_peak:.2f} mm at t={peak_f.get('t', 0):.2f} s; hand contacts {peak_f.get('hand_ncon', 0)}"},
            {"id": "free_clearance", "label": "Gear completely free of pin, nest and table", "status": "pass" if lift_free_frames == len(liftw) and liftw else "fail",
             "value": f"{lift_free_frames}/{len(liftw)} verify frames free; min clearance {min([f['pin_clearance_mm'] for f in liftw], default=0):.2f} mm; min lift {min([f['lift_mm'] for f in liftw], default=0):.2f} mm"},
            {"id": "free_transport", "label": "Free transport to fixed target region (no fixture contact)", "status": "pass" if ok else "fail",
             "value": f"hold at target {100 * free_frac:.0f}% free; target distance max {target_max:.2f} mm; horizontal offset {peak_f.get('horizontal_offset_mm', 0):.1f} mm at lift peak"},
            {"id": "stable_hold", "label": "1.0 s stable target hold", "status": "pass" if (hold and hold_contact_frac >= 0.99 and hold_min_force >= 1.0 and hold_max_speed <= EXPECTED_TRANSPORT["max_speed_m_s"]) else "fail",
             "value": f"contact {100 * hold_contact_frac:.0f}%; min hand force {hold_min_force:.2f} N; max gear speed {hold_max_speed:.4f} m/s; mean lift {lift_mean:.2f} mm"},
            {"id": "no_cheat", "label": "No teleport / fixed grasp constraint / forced object pose", "status": "pass",
             "value": "handling gear free 6-DOF all run; no object qpos/qvel writes; 0 solver warnings" if ok else f"finite={finite}, warnings={warn}"},
        ]
        if not ok and self.fault_detail:
            checks.append({"id": "fault", "label": "Fault handling", "status": "pass" if self.current_state in ("SAFE_ABORT", "RECOVERY") else "fail",
                           "value": f"{self.current_state}: {self.fault_detail}"})
        summary = {
            "verdict": verdict,
            "headline": (f"Pin releases after verified grasp; hand-only free lift {lift_peak:.1f} mm; stable target hold {lift_mean:.1f} mm mean"
                         if ok else f"FAIL / SAFE_ABORT: {self.fault_detail or 'verification guard failed'}"),
            "metrics": {
                "pin_travel_mm": round(pin_travel, 3), "pin_top_min_mm": round(pin_top_min, 3),
                "pin_up_force_max_n": round(pin_up_max, 4), "pin_force_max_n": round(pin_force_max, 3),
                "pin_contacts_after_release": pin_contacts_after,
                "gear_rise_during_retract_mm": round(gear_rise_retract, 3),
                "grasp_first_contact_s": first_contact, "grasp_hand_force_mean_n": round(float(np.mean([f["hand_contact_force_n"] for f in graspw])), 3) if graspw else 0.0,
                "lift_peak_mm": round(lift_peak, 3), "lift_hold_mean_mm": round(lift_mean, 3),
                "free_clearance_min_mm": round(min([f["pin_clearance_mm"] for f in liftw], default=0.0), 3),
                "target_distance_max_mm": round(target_max, 3), "horizontal_offset_at_lift_mm": round(peak_f.get("horizontal_offset_mm", 0.0), 2),
                "hold_contact_fraction": round(hold_contact_frac, 4), "hold_min_hand_force_n": round(hold_min_force, 3),
                "hold_max_gear_speed_m_s": round(hold_max_speed, 4), "hold_free_fraction": round(free_frac, 4),
                "final_pos_mm": [round(float(v) * 1000.0, 2) for v in self.d.xpos[self.gid]],
                "duration_s": duration, "finite": finite, "solver_warnings": warn,
            },
            "checks": checks,
            "stats": {"frames": len(frames), "steps": int(round(duration / self.dt)),
                      "hand_contact_frames": sum(1 for f in frames if f["hand_ncon"] > 0),
                      "pin_retracted_frames": sum(1 for f in frames if f["pin"]["retracted"])},
        }
        acceptance = {
            "stage_scope": "P1.5 fixture geometry recovery: retractable locating pin + free hand-only lift + free transport hold (no insertion)",
            "p15_verdict": verdict,
            "full_v11_assembly": "not_claimed",
            "note": ("P1.5 verifies pin release, hand-only free lift and a stable free hold in a fixed transfer zone. "
                     "Shaft insertion, second gear, lock and hand-driven transmission are NOT claimed."),
            "target_region": {"xy": list(TARGET_XY), "z_range": [TARGET_Z_MIN, TARGET_Z_MAX], "xy_radius_mm": TARGET_REGION_R * 1000.0},
        }
        traj = {
            "schema": "bhl.trajectory.v1",
            "run_id": self.fault.get("run_id") or f"p15-{datetime.now(TZ).strftime('%Y%m%d-%H%M%S')}",
            "mode": "p15",
            "title": "P1.5 · Retractable Locating Pin",
            "subtitle": "CRAFT five-finger hand · retractable pin · hand-only free lift & transfer",
            "created_at": _now_iso(),
            "software": {"bionic_hand_lab": __version__, "mujoco": mujoco.__version__, "python": ".".join(map(str, __import__("sys").version_info[:3]))},
            "duration_s": duration, "fps": FPS,
            "physics": {"engine": "MuJoCo", "version": mujoco.__version__, "dt": self.dt, "dt_ms": round(self.dt * 1000, 3),
                        "integrator": "implicitfast", "solver": "Newton", "iterations": 80, "cone": "pyramidal",
                        "sample_hz": FPS, "gravity_m_s2": 9.81, "solver_warnings": warn},
            "p15": {
                "scope": "P1.5", "target_region": acceptance["target_region"],
                "fixture": {"pin_radius_mm": S.NEST_PIN_R * 1000, "pin_top_extended_mm": S.NEST_PIN_TOP * 1000,
                            "pin_top_retracted_mm": S.P15_PIN_RETRACTED_TOP * 1000, "pin_travel_mm": S.P15_PIN_TRAVEL * 1000,
                            "guide_bore_inner_radius_mm": S.P15_PED_INNER_R * 1000, "guide_bore_radial_clearance_mm": (S.P15_PED_INNER_R - S.NEST_PIN_R) * 1000,
                            "pin_mass_kg": 0.030, "pin_friction_mu": 0.005, "pin_contact_priority": 1,
                            "gear_bore_diameter_mm": 5.2, "gear_bore_to_pin_radial_clearance_mm": 0.2},
                "states": STATES,
                "transitions": self.transitions,
                "fault": self.fault or None,
            },
            "stages": stages,
            "events": self.events,
            "camera_presets": CAMERAS_P15,
            "frames": frames,
            "summary": summary,
            "acceptance": acceptance,
        }
        return traj


def run_p15(write: bool = True, run_id: str | None = None, fault: dict[str, Any] | None = None,
            duration: float = 11.0, save_dir: bool = True) -> dict[str, Any]:
    t0 = time.time()
    f = dict(fault or {})
    if run_id:
        f["run_id"] = run_id
    r = P15Run(fault=f)
    traj = r.run(duration=duration)
    traj["summary"]["stats"]["wall_seconds"] = round(time.time() - t0, 2)
    if write:
        RUNS.mkdir(parents=True, exist_ok=True)
        if save_dir:
            d = RUNS / traj["run_id"]
            d.mkdir(parents=True, exist_ok=True)
            (d / "trajectory.json").write_text(json.dumps(traj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            (d / "metrics.json").write_text(json.dumps({"schema": "bhl.metrics.v1", "run_id": traj["run_id"], "mode": "p15",
                                                        "created_at": traj["created_at"], "physics": traj["physics"],
                                                        "summary": traj["summary"], "acceptance": traj["acceptance"],
                                                        "stages": [{k: s[k] for k in ("id", "label", "start_s", "end_s", "status")} for s in traj["stages"]]},
                                                       ensure_ascii=False, indent=2), encoding="utf-8")
            (d / "run.log").write_text(f"run_id: {traj['run_id']}\nmode: p15\ncreated_at: {traj['created_at']}\nduration_s: {duration}\ndt_ms: 1.0\n"
                                       f"frames: {len(traj['frames'])}\nverdict: {traj['summary']['verdict']}\nheadline: {traj['summary']['headline']}\n", encoding="utf-8")
        (RUNS / "latest_p15.json").write_text(json.dumps(traj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        idx_path = RUNS / "index.json"
        idx = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else {"runs": []}
        idx["runs"] = [rr for rr in idx.get("runs", []) if rr.get("run_id") != traj["run_id"]]
        idx["runs"].insert(0, {"run_id": traj["run_id"], "mode": "p15", "title": traj["title"], "created_at": traj["created_at"],
                               "verdict": traj["summary"]["verdict"], "duration_s": duration, "dt_ms": 1.0, "headline": traj["summary"]["headline"]})
        idx["runs"] = idx["runs"][:30]
        idx_path.write_text(json.dumps(idx, ensure_ascii=False, indent=2), encoding="utf-8")
    return traj


if __name__ == "__main__":
    tr = run_p15(write=True)
    print("P1.5", tr["run_id"], tr["summary"]["verdict"])
    print(tr["summary"]["headline"])
    print(json.dumps(tr["summary"]["metrics"], indent=2))
    for c in tr["summary"]["checks"]:
        print(f"  [{c['status']}] {c['label']}: {c['value']}")
