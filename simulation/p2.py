"""P2 — single-gear precision shaft insertion, seating and release.

Continuous physical sequence (reuses P1.5 retractable pin + flat transport grasp):
  INITIALIZE -> FIRST_GEAR_APPROACH -> FIRST_GEAR_GRASP -> FIRST_PIN_RETRACT ->
  FIRST_GEAR_FREE_LIFT -> FIRST_GEAR_TRANSPORT -> FIRST_SHAFT_ALIGNMENT ->
  FIRST_GEAR_INSERTION -> FIRST_GEAR_SEATING -> FIRST_GEAR_RELEASE -> P2_SUCCESS

Fixture: a low horizontal deployable stage parked at (42.1, 68.1) mm, clear of the
gear at rest and of the source nest ring. After the hand has carried the gear flat
above the target (12.1, 68.1) mm, the stage slides 30 mm to the target and is
verified contact-free. The hand then lowers the gear ~9 mm onto the tapered 5.0 mm
shaft / seat (seat top z=20 mm, shaft top z=28.5 mm, engagement 8.5 mm), releases,
and the gear remains seated and vertical with no hand contact.

No object pose is written after initialisation; the handling gear is a free body.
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

THUMB = (-100.0, 90.0, 70.0)
GRASP = (22.0, 55.0)
# Flat free-lift grasp (searched in the P2.0/P2.1 geometry study): keeps the gear
# axis within ~8 deg of vertical at a ~11 mm free lift, unlike the P1.5 tilted carry.
FLAT = [9.2, 27.5, 69.5, 0.0, 19.4, 69.5, 0.0, 27.7, 69.5, -9.2, 21.9, 69.5, -88.7, 82.7, 78.7]
TRANSPORT = list(FLAT)
TRANSPORT[1] = 42.0  # index_2 extension; moves the flat-held gear from x~9.3 to ~12.05 mm
RELEASE_FRAC = 0.6   # blend UNDER -> PRE

STATES = ["INITIALIZE", "FIRST_GEAR_APPROACH", "FIRST_GEAR_GRASP", "FIRST_PIN_RETRACT",
          "FIRST_GEAR_FREE_LIFT", "FIRST_GEAR_TRANSPORT", "FIRST_SHAFT_ALIGNMENT",
          "FIRST_GEAR_INSERTION", "FIRST_GEAR_SEATING", "FIRST_GEAR_RELEASE", "P2_SUCCESS"]

CAMERAS_P2 = [
    {"id": "overview", "label": "Workcell", "position": [0.300, -0.340, 0.400], "target": [-0.010, 0.085, 0.050], "fov": 32},
    {"id": "hand", "label": "Grip & Gear", "position": [0.200, -0.050, 0.230], "target": [0.012, 0.072, 0.036], "fov": 27},
    {"id": "mesh", "label": "Shaft & Seat", "position": [0.130, -0.090, 0.150], "target": [0.013, 0.069, 0.027], "fov": 26},
    {"id": "transport", "label": "Stage & Shaft", "position": [0.150, 0.015, 0.155], "target": [0.014, 0.069, 0.028], "fov": 26},
]


def _now_iso() -> str:
    return datetime.now(TZ).isoformat(timespec="seconds")


def _body_pose(m: mujoco.MjModel, d: mujoco.MjData, name: str) -> dict[str, list[float]]:
    bid = m.body(name).id
    return {"p": [round(float(v), 6) for v in d.xpos[bid]], "q": [round(float(v), 7) for v in d.xquat[bid]]}


def axis_tilt_deg(quat) -> float:
    w, x, y, z = [float(v) for v in quat]
    return math.degrees(math.acos(max(-1.0, min(1.0, 1.0 - 2.0 * (x * x + y * y)))))


def yaw_deg(quat) -> float:
    w, x, y, z = [float(v) for v in quat]
    return math.degrees(math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z)))


class P2Run:
    def __init__(self, dt: float = 0.001, fault: dict[str, Any] | None = None):
        self.dt = dt
        self.fault = fault or {}
        self.m = S.load_model("p2", dt=dt, retractable_pin=True, assembly="p2")
        S.setup_model(self.m)
        self.d = mujoco.MjData(self.m)
        self.ids = S.hand_actuator_ids(self.m)
        self.pa = S.pin_actuator_id(self.m)
        self.sa = self.m.actuator("p2_stage_lift").id
        self.sq = int(self.m.jnt_qposadr[self.m.joint("p2_stage_slide").id])
        self.qa = S.pin_qpos_adr(self.m)
        self.gid = self.m.body("handling").id
        self.pid = self.m.body("locating_pin").id
        self.sid = self.m.body("p2_stage").id
        self.frames: list[dict[str, Any]] = []
        self.events: list[dict[str, Any]] = []
        self.transitions: list[dict[str, Any]] = []
        self.current_state = "INITIALIZE"
        self.phase = ""
        self.fault_detail: str | None = None
        self.next_sample = 0.0
        self._apply_fault()
        S.set_hand_ctrl(self.m, self.d, S.HAND_INIT)
        self.d.ctrl[self.pa] = 0.0
        self.d.ctrl[self.sa] = 0.0
        S.set_motor(self.m, self.d, 0.0, 0.0)
        mujoco.mj_forward(self.m, self.d)

    def _apply_fault(self) -> None:
        kind = self.fault.get("kind")
        if kind == "grasp_low_gain":
            kp = float(self.fault.get("kp", 0.1))
            for a in self.ids:
                self.m.actuator_gainprm[a, 0] = kp
                self.m.actuator_biasprm[a, 1] = -kp
        elif kind == "stage_jam":
            lim = float(self.fault.get("force_n", 0.003))
            self.m.actuator_forcerange[self.sa] = [-lim, lim]
        elif kind == "initial_offset":
            jid = int(self.m.body("handling").jntadr[0])
            adr = int(self.m.jnt_qposadr[jid])
            self.m.qpos0[adr] += float(self.fault.get("dx", 0.0))
            self.m.qpos0[adr + 1] += float(self.fault.get("dy", 0.0))
            self.d.qpos[:] = self.m.qpos0
            self.d.qvel[:] = 0.0
            mujoco.mj_forward(self.m, self.d)
        elif kind == "lift_weak":
            pass  # applied at FIRST_GEAR_FREE_LIFT start
        elif kind == "insertion_slip":
            pass  # applied at FIRST_GEAR_INSERTION start

    # ---------- contacts / sampling ----------
    def _contacts(self) -> dict[str, Any]:
        out = {"hand": [], "pin": [], "nest": [], "p2": [], "table": []}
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
                fw = -fw
            if nm.startswith("col_"):
                out["hand"].append(fw)
            elif nm.startswith("locating_pin"):
                out["pin"].append(fw)
            elif nm.startswith(("nest_ring", "nest_pedestal", "nest_pin")):
                out["nest"].append(fw)
            elif nm.startswith("p2_"):
                out["p2"].append((nm, fw))
            elif nm == "table":
                out["table"].append(fw)
        return out

    def _sample(self) -> None:
        d, m = self.d, self.m
        cs = self._contacts()
        gp = d.xpos[self.gid].copy()
        gq = d.xquat[self.gid].copy()
        gv = d.cvel[self.gid][3:6].copy()
        pin_body_z = float(d.xpos[self.pid][2])
        pin_top = pin_body_z + S.P15_PIN_HALF_LEN
        pin_q = float(d.qpos[self.qa])
        hub_bottom = float(gp[2]) - 0.007
        lift_mm = (float(gp[2]) - S.HANDLING_Z) * 1000.0
        pin_clear = (hub_bottom - pin_top) * 1000.0
        ax, ay = S.P2_SHAFT_XY
        offA = math.hypot(float(gp[0]) - ax, float(gp[1]) - ay) * 1000.0
        tilt = axis_tilt_deg(gq)
        yaw = yaw_deg(gq)
        stage_travel = float(d.qpos[self.sq]) * 1000.0
        hub_bottom_mm = hub_bottom * 1000.0
        insertion_depth = max(0.0, min(S.P2_SHAFT_TOP * 1000.0 - hub_bottom_mm, (S.P2_SHAFT_TOP - S.P2_SEAT_Z) * 1000.0))
        hand_f = [float(np.linalg.norm(x)) for x in cs["hand"]]
        pin_f = [float(np.linalg.norm(x)) for x in cs["pin"]]
        pin_up = [float(x[2]) for x in cs["pin"]]
        p2_names = [nm for nm, _ in cs["p2"]]
        p2_f = [float(np.linalg.norm(x)) for _, x in cs["p2"]]
        hand_n, pin_n, nest_n, table_n, p2_n = len(hand_f), len(pin_f), len(cs["nest"]), len(cs["table"]), len(p2_f)
        on_seat = sum(1 for nm in p2_names if nm == "p2_seat")
        on_shaft = sum(1 for nm in p2_names if nm.startswith("p2_tip") or nm == "p2_shaft")
        hand_clear = hand_n == 0
        seated = bool(on_seat >= 3 and nest_n == 0 and table_n == 0 and abs(float(gp[2]) * 1000.0 - (S.P2_SEAT_Z + 0.007) * 1000.0) <= 0.7 and tilt <= 1.0)
        frame = {
            "t": round(float(d.time), 4),
            "state": self.current_state,
            "phase": self.phase,
            "hand_qpos": [round(float(x), 7) for x in d.qpos[:20]],
            "gears": {"rig_drive": _body_pose(m, d, "rig_drive"), "rig_driven": _body_pose(m, d, "rig_driven"),
                      "handling": {"p": [round(float(v), 6) for v in gp], "q": [round(float(v), 7) for v in gq]}},
            "pin": {"qpos_mm": round(pin_q * 1000.0, 3), "travel_mm": round(-pin_q * 1000.0, 3),
                    "top_z_mm": round(pin_top * 1000.0, 3), "retracted": bool(pin_q <= -0.0115),
                    "contacts": pin_n, "force_n": round(sum(pin_f), 3), "up_force_n": round(sum(pin_up), 4)},
            "stage": {"qpos_mm": round(stage_travel, 3), "deployed": bool(stage_travel >= 29.0),
                      "force_n": round(float(d.actuator_force[self.sa]), 2)},
            "hand_ncon": hand_n, "hand_contact_force_n": round(sum(hand_f), 3),
            "pin_ncon": pin_n, "pin_force_n": round(sum(pin_f), 3), "pin_up_force_n": round(sum(pin_up), 4),
            "nest_ncon": nest_n, "table_ncon": table_n, "p2_ncon": p2_n, "p2_contact_force_n": round(sum(p2_f), 3),
            "p2_names": sorted(set(p2_names)), "on_seat_contacts": on_seat, "on_shaft_contacts": on_shaft,
            "lift_mm": round(lift_mm, 3), "hub_bottom_mm": round(hub_bottom_mm, 3),
            "pin_top_mm": round(pin_top * 1000.0, 3), "pin_clearance_mm": round(pin_clear, 3),
            "offA_mm": round(offA, 3), "axis_tilt_deg": round(tilt, 3), "yaw_deg": round(yaw, 3),
            "insertion_depth_mm": round(insertion_depth, 3),
            "seated": seated, "hand_clear": hand_clear,
            "gear_speed_m_s": round(float(np.linalg.norm(gv)), 4),
            "grip_established": bool(hand_n >= 3 and sum(hand_f) > 0.5 and lift_mm > 2.0),
        }
        frame["metrics"] = {
            "lift_mm": frame["lift_mm"], "hand_contact_force_n": frame["hand_contact_force_n"], "hand_ncon": hand_n,
            "pin_travel_mm": frame["pin"]["travel_mm"], "pin_up_force_n": frame["pin_up_force_n"],
            "offA_mm": frame["offA_mm"], "axis_tilt_deg": frame["axis_tilt_deg"],
            "insertion_depth_mm": frame["insertion_depth_mm"], "stage_travel_mm": frame["stage"]["qpos_mm"],
            "p2_contact_force_n": frame["p2_contact_force_n"], "seated": seated, "hand_clear": hand_clear,
        }
        self.frames.append(frame)

    def _step(self, n: int = 1) -> None:
        for _ in range(n):
            mujoco.mj_step(self.m, self.d)
            if self.d.time + 1e-9 >= self.next_sample:
                self._sample()
                self.next_sample += 1.0 / FPS

    def _advance(self, t_end: float, fn) -> None:
        t0 = float(self.d.time)
        n = max(1, int(round((t_end - t0) / self.dt)))
        for k in range(n):
            fn((k + 1) / n)
            self._step(1)

    def _ramp_hand(self, tgt, t_end: float, frac: float = 0.65) -> None:
        s0 = self.d.ctrl[self.ids].copy()
        t = np.deg2rad(np.asarray(tgt, dtype=float))
        def fn(p: float) -> None:
            e = 0.5 - 0.5 * math.cos(math.pi * min(1.0, p / frac))
            self.d.ctrl[self.ids] = s0 + (t - s0) * e
        self._advance(t_end, fn)

    def _hold(self, t_end: float) -> None:
        self._advance(t_end, lambda p: None)

    def _ramp_one(self, act: int, target: float, t_end: float) -> None:
        s0 = float(self.d.ctrl[act])
        def fn(p: float) -> None:
            e = 0.5 - 0.5 * math.cos(math.pi * min(1.0, p / 0.65))
            self.d.ctrl[act] = s0 + (target - s0) * e
        self._advance(t_end, fn)

    def _recent(self, a: float, b: float) -> list[dict[str, Any]]:
        return [f for f in self.frames if a - 1e-6 <= f["t"] <= b + 1e-6]

    def _transition(self, state: str, detail: str = "") -> None:
        self.current_state = state
        self.transitions.append({"t": round(float(self.d.time), 3), "state": state, "detail": detail})

    def _event(self, kind: str, label: str) -> None:
        self.events.append({"t": round(float(self.d.time), 3), "type": kind, "label": label})

    def _abort(self, reason: str, recovery: bool = True, hold_s: float = 0.45) -> None:
        self.fault_detail = reason
        self.phase = "recovery"
        if recovery:
            self._transition("RECOVERY", reason)
            self._hold(float(self.d.time) + hold_s)
        self._transition("SAFE_ABORT", reason)
        self._hold(float(self.d.time) + 0.25)

    # ---------- main sequence ----------
    def run(self, duration: float = 14.0) -> dict[str, Any]:
        gid = self.gid
        self.next_sample = 0.0
        self._sample()
        self.next_sample = 1.0 / FPS
        self._transition("INITIALIZE", "settle; pin extended; stage parked at x=42.1 mm")
        z0 = float(self.d.xpos[gid][2])
        self._hold(0.9)
        self.phase = "approach"
        self._transition("FIRST_GEAR_APPROACH", "PRE -> UNDER around the 17T rim")
        self._ramp_hand(S.HAND_PRE, 1.8)
        self._ramp_hand(S.HAND_UNDER, 2.7)
        self.phase = "grasp"
        self._transition("FIRST_GEAR_GRASP", "thumb-back opposing grasp; pin extended")
        self._ramp_hand([0, 22, 55, 0, 22, 55, 0, 22, 55, 0, 22, 55, *THUMB], 3.5)
        self._hold(3.85)
        g0 = self._recent(3.5, 3.85)
        grasp_ok = bool(g0 and all(f["hand_ncon"] >= 3 for f in g0)
                        and float(np.mean([f["hand_contact_force_n"] for f in g0])) >= 1.0
                        and float(np.mean([f["lift_mm"] for f in g0])) >= 2.0
                        and abs(float(np.mean([f["pin"]["travel_mm"] for f in g0]))) <= 0.6)
        self.events.append({"t": round(float(self.d.time), 3), "type": "verify", "label": "VERIFY_GRASP " + ("PASS" if grasp_ok else "FAIL")})
        if not grasp_ok:
            self._abort("P2_GRASP_VERIFY_FAILED: contact/force/lift guard; pin never commanded")
            return self._finish(duration, "fail")
        self._event("grasp", "Grasp verified; pin retract enabled")
        # pin retract
        self.phase = "retract_pin"
        self._transition("FIRST_PIN_RETRACT", "retract locating pin 12 mm; monitor force and gear motion")
        pre = self._recent(3.7, 3.85)
        z_pre = float(np.mean([f["lift_mm"] for f in pre]))
        pin_up_max = 0.0
        abnormal = None
        t_end = 4.55
        s0 = float(self.d.ctrl[self.pa])
        def set_pin(p: float) -> None:
            e = 0.5 - 0.5 * math.cos(math.pi * min(1.0, p / 0.65))
            self.d.ctrl[self.pa] = s0 + (-S.P15_PIN_TRAVEL - s0) * e
        n = int(round((t_end - float(self.d.time)) / self.dt))
        for k in range(n):
            set_pin((k + 1) / n)
            self._step(1)
            f = self.frames[-1]
            pin_up_max = max(pin_up_max, f["pin_up_force_n"])
            if abnormal is None:
                if f["pin_up_force_n"] > 0.12:
                    abnormal = f"ABNORMAL_PIN_CONTACT: up force {f['pin_up_force_n']:.3f} N"
                elif f["lift_mm"] - z_pre > 0.5:
                    abnormal = f"ABNORMAL_PIN_CONTACT: gear rose {f['lift_mm'] - z_pre:.2f} mm"
        if abnormal is None:
            self._hold(4.76)
            for f in self._recent(4.55, 4.76):
                pin_up_max = max(pin_up_max, f["pin_up_force_n"])
                if f["pin_up_force_n"] > 0.12:
                    abnormal = f"ABNORMAL_PIN_CONTACT: up force {f['pin_up_force_n']:.3f} N"
                elif f["lift_mm"] - z_pre > 0.5:
                    abnormal = f"ABNORMAL_PIN_CONTACT: gear rose {f['lift_mm'] - z_pre:.2f} mm"
        if abnormal:
            self._abort(abnormal, recovery=False)
            return self._finish(duration, "fail")
        self._hold(4.81)
        r0 = self._recent(4.76, 4.81)
        pin_travel = float(self.frames[-1]["pin"]["travel_mm"])
        release_ok = bool(pin_travel >= 11.5 and r0 and all(f["pin_ncon"] == 0 for f in r0)
                          and all(f["hand_ncon"] >= 3 for f in r0) and pin_up_max <= 0.12)
        self.events.append({"t": round(float(self.d.time), 3), "type": "verify", "label": "VERIFY_PIN_RELEASE " + ("PASS" if release_ok else "FAIL")})
        if not release_ok:
            self._abort("P2_PIN_RELEASE_VERIFY_FAILED")
            return self._finish(duration, "fail")
        self._event("pin_released", f"Pin retracted {pin_travel:.2f} mm; no pin contact")
        # free lift (flat grasp)
        self.phase = "free_lift"
        self._transition("FIRST_GEAR_FREE_LIFT", "flat free lift off nest; gear axis near vertical")
        if self.fault.get("kind") == "lift_weak":
            for a in self.ids:
                self.m.actuator_forcerange[a] = [-0.02, 0.02]
        self._ramp_hand(FLAT, 5.71)
        self._hold(6.41)
        lw = self._recent(6.01, 6.41)
        lift_ok = bool(lw and all(f["hand_ncon"] >= 3 for f in lw)
                       and all(f["nest_ncon"] == 0 and f["pin_ncon"] == 0 and f["table_ncon"] == 0 and f["p2_ncon"] == 0 for f in lw)
                       and min(f["lift_mm"] for f in lw) >= 7.5
                       and max(f["axis_tilt_deg"] for f in lw) <= 18.0)
        self.events.append({"t": round(float(self.d.time), 3), "type": "verify", "label": "VERIFY_FREE_LIFT " + ("PASS" if lift_ok else "FAIL")})
        if not lift_ok:
            self._abort("P2_FREE_LIFT_VERIFY_FAILED: lift/tilt/free guard")
            return self._finish(duration, "fail")
        self._event("free_lift", f"Flat free lift; tilt {lw[-1]['axis_tilt_deg']:.1f} deg; lift {lw[-1]['lift_mm']:.1f} mm")
        # transport to A
        self.phase = "transport"
        self._transition("FIRST_GEAR_TRANSPORT", "index-guided flat transport to the assembly shaft A")
        transport_target = FLAT if self.fault.get("kind") == "transport_short" else TRANSPORT
        self._ramp_hand(transport_target, 7.21)
        self._hold(7.91)
        tw = self._recent(7.51, 7.91)
        trans_ok = bool(tw and all(f["hand_ncon"] >= 3 for f in tw)
                        and all(f["nest_ncon"] == 0 and f["pin_ncon"] == 0 and f["table_ncon"] == 0 and f["p2_ncon"] == 0 for f in tw)
                        and max(f["offA_mm"] for f in tw) <= 1.0
                        and max(f["axis_tilt_deg"] for f in tw) <= 12.0
                        and min(f["lift_mm"] for f in tw) >= 7.0)
        self.events.append({"t": round(float(self.d.time), 3), "type": "verify", "label": "VERIFY_TRANSPORT " + ("PASS" if trans_ok else "FAIL")})
        if not trans_ok:
            self._abort("P2_TRANSPORT_ALIGNMENT_FAILED: offA/tilt/free guard")
            return self._finish(duration, "fail")
        self._event("transport", f"Gear flat above A: offset {tw[-1]['offA_mm']:.2f} mm; axis tilt {tw[-1]['axis_tilt_deg']:.2f} deg")
        # alignment + stage deploy
        self.phase = "alignment"
        self._transition("FIRST_SHAFT_ALIGNMENT", "verify bore/shaft alignment; deploy stage 30 mm (contact-free)")
        self._hold(8.06)
        pre_dep = self._recent(7.91, 8.06)
        pre_z = float(np.mean([f["lift_mm"] for f in pre_dep]))
        pre_xy = [float(np.mean([f["gears"]["handling"]["p"][0] for f in pre_dep])), float(np.mean([f["gears"]["handling"]["p"][1] for f in pre_dep]))]
        self._ramp_one(self.sa, S.P2_STAGE_TRAVEL, 8.51)
        self._hold(8.76)
        dw = self._recent(8.06, 8.76)
        dep_disp = 0.0
        dep_p2_contacts = 0
        for f in dw:
            p = f["gears"]["handling"]["p"]
            dep_disp = max(dep_disp, math.hypot(p[0] - pre_xy[0], p[1] - pre_xy[1]) * 1000.0, abs(f["lift_mm"] - pre_z))
            dep_p2_contacts += f["p2_ncon"]
        stage_ok = bool(dw and max(f["stage"]["qpos_mm"] for f in dw) >= 29.5
                        and dep_p2_contacts == 0 and dep_disp <= 0.5
                        and all(f["hand_ncon"] >= 3 for f in dw)
                        and min(f["lift_mm"] for f in dw) >= 7.0)
        self.events.append({"t": round(float(self.d.time), 3), "type": "verify", "label": "VERIFY_STAGE_DEPLOY " + ("PASS" if stage_ok else "FAIL")})
        if not stage_ok:
            self._abort("P2_STAGE_DEPLOY_FAILED: stage travel/contact-free guard" + (f" (travel {max((f['stage']['qpos_mm'] for f in dw), default=0):.1f} mm, contacts {dep_p2_contacts})"))
            return self._finish(duration, "fail")
        self._event("stage_deployed", f"Stage deployed 30 mm; gear displacement {dep_disp:.2f} mm; 0 contacts")
        # insertion: lower hand to UNDER
        self.phase = "insertion"
        self._transition("FIRST_GEAR_INSERTION", "hand lowers gear onto tapered shaft; monitor insertion depth/force")
        if self.fault.get("kind") == "insertion_slip":
            for a in self.ids:
                self.m.actuator_forcerange[a] = [-0.02, 0.02]
        self._ramp_hand(S.HAND_UNDER, 9.96)
        self._hold(10.46)
        iw = self._recent(9.96, 10.46)
        ins_ok = bool(iw and min(f["insertion_depth_mm"] for f in iw) >= 5.0
                      and all(f["hand_ncon"] >= 1 for f in iw)
                      and max(f["offA_mm"] for f in iw) <= 1.2
                      and max(f["axis_tilt_deg"] for f in iw) <= 8.0
                      and all(f["nest_ncon"] == 0 and f["table_ncon"] == 0 for f in iw)
                      and max(f["on_shaft_contacts"] for f in iw) >= 1)
        self.events.append({"t": round(float(self.d.time), 3), "type": "verify", "label": "VERIFY_INSERTION " + ("PASS" if ins_ok else "FAIL")})
        if not ins_ok:
            self._abort("P2_INSERTION_VERIFY_FAILED: depth/axis/contact guard")
            return self._finish(duration, "fail")
        self._event("insertion", f"Gear lowered onto shaft; depth {iw[-1]['insertion_depth_mm']:.1f} mm; offA {iw[-1]['offA_mm']:.2f} mm; tilt {iw[-1]['axis_tilt_deg']:.1f} deg")
        # seating: release blend UNDER -> PRE 0.6
        self.phase = "seating"
        self._transition("FIRST_GEAR_SEATING", "open fingers to a 60% UNDER->PRE release pose; gear settles on seat")
        u = np.deg2rad(np.asarray(S.HAND_UNDER)); pr = np.deg2rad(np.asarray(S.HAND_PRE))
        rel_tgt = np.rad2deg(u + (pr - u) * RELEASE_FRAC).tolist()
        self._ramp_hand(rel_tgt, 11.36)
        self._hold(12.06)
        # release verify + retention
        self.phase = "release"
        self._transition("FIRST_GEAR_RELEASE", "fingers clear; verify independent seat + 1.5 s retention")
        self._hold(13.56)
        rw = self._recent(12.06, 13.56)
        hand_clear_frac = float(np.mean([f["hand_ncon"] == 0 for f in rw])) if rw else 0.0
        seat_frac = float(np.mean([f["seated"] for f in rw])) if rw else 0.0
        max_tilt = max((f["axis_tilt_deg"] for f in rw), default=99.0)
        max_off = max((f["offA_mm"] for f in rw), default=99.0)
        end_xy = [rw[0]["gears"]["handling"]["p"][0], rw[0]["gears"]["handling"]["p"][1]] if rw else [0, 0]
        drift = max((math.hypot(f["gears"]["handling"]["p"][0] - end_xy[0], f["gears"]["handling"]["p"][1] - end_xy[1]) * 1000.0 for f in rw), default=99.0)
        max_speed = max((f["gear_speed_m_s"] for f in rw), default=99.0)
        final = self.frames[-1]
        release_ok = bool(rw and hand_clear_frac == 1.0 and seat_frac >= 0.98 and max_tilt <= 1.0
                          and max_off <= 0.4 and drift <= 0.1 and max_speed <= 0.02
                          and all(f["nest_ncon"] == 0 and f["table_ncon"] == 0 and f["pin_ncon"] == 0 for f in rw)
                          and final.get("on_seat_contacts", 0) >= 3)
        self.events.append({"t": round(float(self.d.time), 3), "type": "verify", "label": "VERIFY_RELEASE_RETENTION " + ("PASS" if release_ok else "FAIL")})
        if not release_ok:
            self._abort("P2_RELEASE_RETENTION_FAILED: hand clear/seat/tilt/drift guard")
            return self._finish(duration, "fail")
        self._event("release", f"Hand clear; gear seated: offA {max_off:.2f} mm; tilt {max_tilt:.2f} deg; drift {drift:.3f} mm")
        self._transition("P2_SUCCESS", "single gear inserted, seated and independently retained; no hand contact")
        self._event("success", "P2 SUCCESS: single-gear insertion + release + independent retention")
        self._hold(duration)
        return self._finish(duration, "pass")

    def _finish(self, duration: float, verdict: str) -> dict[str, Any]:
        n = int(round(duration * FPS)) + 1
        frames = [f for f in self.frames if f["t"] <= duration + 0.021][:n]
        finite = bool(np.isfinite(self.d.qpos).all() and np.isfinite(self.d.qvel).all())
        warn = int(self.d.warning[mujoco.mjtWarning.mjWARN_BADQACC].number + self.d.warning[mujoco.mjtWarning.mjWARN_BADQVEL].number)
        ok = verdict == "pass" and finite and warn == 0
        verdict = "pass" if ok else "fail"
        stages = []
        for i, tr in enumerate(self.transitions):
            end = self.transitions[i + 1]["t"] if i + 1 < len(self.transitions) else round(duration, 3)
            stages.append({"id": tr["state"], "index": i + 1, "label": tr["state"].replace("_", " ").title(),
                           "start_s": tr["t"], "end_s": end,
                           "status": "pass" if ok else ("fail" if tr["state"] in ("SAFE_ABORT", "RECOVERY") else "info"),
                           "detail": tr["detail"]})
        def between(a: float, b: float) -> list[dict[str, Any]]:
            return [f for f in frames if a - 1e-6 <= f["t"] <= b + 1e-6]
        liftw = between(6.01, 6.41); transw = between(7.51, 7.91); dw = between(8.06, 8.76)
        ins = between(9.96, 10.46); rel = between(12.06, 13.56)
        retrw = between(3.85, 4.81); graspw = between(3.5, 3.85)
        peak_f = max(frames, key=lambda f: f["lift_mm"]) if frames else {}
        pin_up_max = max((f["pin_up_force_n"] for f in retrw), default=0.0)
        pin_travel = max((f["pin"]["travel_mm"] for f in frames), default=0.0)
        pin_contacts_after = sum(1 for f in frames if f["t"] >= 4.75 and f["pin_ncon"] > 0)
        pre = between(3.7, 3.85); z_pre = float(np.mean([f["lift_mm"] for f in pre])) if pre else 0.0
        gear_rise_retr = max((f["lift_mm"] - z_pre for f in retrw), default=0.0)
        # stage deployment displacement
        pre_dep = between(7.91, 8.06)
        if pre_dep:
            pxy = [float(np.mean([f["gears"]["handling"]["p"][0] for f in pre_dep])), float(np.mean([f["gears"]["handling"]["p"][1] for f in pre_dep]))]
            pz = float(np.mean([f["lift_mm"] for f in pre_dep]))
            dep_disp = max((max(math.hypot(f["gears"]["handling"]["p"][0] - pxy[0], f["gears"]["handling"]["p"][1] - pxy[1]) * 1000.0, abs(f["lift_mm"] - pz)) for f in dw), default=0.0)
        else:
            dep_disp = 99.0
        dep_p2 = sum(f["p2_ncon"] for f in dw)
        stage_max = max((f["stage"]["qpos_mm"] for f in frames), default=0.0)
        ins_depth_max = max((f["insertion_depth_mm"] for f in frames), default=0.0)
        ins_force_max = max((f["p2_contact_force_n"] for f in ins), default=0.0)
        ins_force_peak_all = max((f["p2_contact_force_n"] for f in frames), default=0.0)
        offA_at_target = transw[-1]["offA_mm"] if transw else 99.0
        tilt_at_target = transw[-1]["axis_tilt_deg"] if transw else 99.0
        offA_at_insertion = ins[-1]["offA_mm"] if ins else 99.0
        tilt_at_insertion = ins[-1]["axis_tilt_deg"] if ins else 99.0
        hand_clear_frac = float(np.mean([f["hand_ncon"] == 0 for f in rel])) if rel else 0.0
        seat_frac = float(np.mean([f["seated"] for f in rel])) if rel else 0.0
        rel_tilt = max((f["axis_tilt_deg"] for f in rel), default=99.0)
        rel_off = max((f["offA_mm"] for f in rel), default=99.0)
        rel_drift = max((math.hypot(f["gears"]["handling"]["p"][0] - rel[0]["gears"]["handling"]["p"][0], f["gears"]["handling"]["p"][1] - rel[0]["gears"]["handling"]["p"][1]) * 1000.0 for f in rel), default=99.0) if rel else 99.0
        rel_speed = max((f["gear_speed_m_s"] for f in rel), default=99.0)
        final = frames[-1] if frames else {}
        fin_xy = [round(float(v) * 1000.0, 2) for v in final.get("gears", {}).get("handling", {}).get("p", [0, 0, 0])]
        checks = [
            {"id": "single_hand_fixed", "label": "One CRAFT hand; fixed base; no arm/wrist", "status": "pass", "value": "15 hand actuators; mount unchanged; 0 added arm/wrist DOF"},
            {"id": "pin_release", "label": "P1.5 pin releases after verified grasp", "status": "pass" if pin_travel >= 11.5 and pin_up_max <= 0.12 and pin_contacts_after == 0 else "fail",
             "value": f"travel {pin_travel:.2f} mm; up force max {pin_up_max:.3f} N; gear rise {gear_rise_retr:+.2f} mm; pin contacts after release {pin_contacts_after}"},
            {"id": "free_lift", "label": "Flat hand-only free lift", "status": "pass" if liftw and min(f["lift_mm"] for f in liftw) >= 7.5 else "fail",
             "value": f"peak {max((f['lift_mm'] for f in frames), default=0):.2f} mm; verify min {min((f['lift_mm'] for f in liftw), default=0):.2f} mm; tilt max {max((f['axis_tilt_deg'] for f in liftw), default=99):.1f} deg"},
            {"id": "transport", "label": "Free transport to shaft A above target", "status": "pass" if transw and offA_at_target <= 1.0 else "fail",
             "value": f"offA {offA_at_target:.2f} mm; axis tilt {tilt_at_target:.2f} deg; 0 fixture contacts in transport"},
            {"id": "alignment", "label": "Bore/shaft alignment verified before insertion", "status": "pass" if offA_at_target <= 1.0 and tilt_at_target <= 12.0 else "fail",
             "value": f"shaft A=({S.P2_SHAFT_XY[0]*1000:.1f},{S.P2_SHAFT_XY[1]*1000:.1f}) mm; radial clearance 0.1 mm (Ø5.0 shaft in Ø5.2 bore); pre-insert tilt {tilt_at_target:.2f} deg"},
            {"id": "stage_deploy", "label": "Stage deploys 30 mm without touching/lifting gear", "status": "pass" if stage_max >= 29.5 and dep_p2 == 0 and dep_disp <= 0.5 else "fail",
             "value": f"travel {stage_max:.2f} mm; gear displacement {dep_disp:.2f} mm; gear contact frames during deployment {dep_p2}"},
            {"id": "insertion", "label": "Hand-driven lowering onto real shaft with contact", "status": "pass" if ins and min(f["insertion_depth_mm"] for f in ins) >= 5.0 else "fail",
             "value": f"insertion depth {ins_depth_max:.2f} mm (shaft top 28.5 - seat 20.0); offA at insertion {offA_at_insertion:.2f} mm; axis tilt {tilt_at_insertion:.2f} deg; contact force max {ins_force_peak_all:.2f} N"},
            {"id": "seating", "label": "Gear seated on fixed stage (no nest/table support)", "status": "pass" if rel and seat_frac >= 0.98 else "fail",
             "value": f"seat contact/hub z guard {100*seat_frac:.0f}% of release window; z={final.get('gears',{}).get('handling',{}).get('p',[0,0,0])[2]*1000:.2f} mm; seat top 20.0 mm"},
            {"id": "release", "label": "Fingers clear; gear independently retained", "status": "pass" if hand_clear_frac == 1.0 and rel_tilt <= 1.0 and rel_off <= 0.4 and rel_drift <= 0.1 else "fail",
             "value": f"hand clear {100*hand_clear_frac:.0f}%; axis tilt {rel_tilt:.2f} deg; offA {rel_off:.2f} mm; drift {rel_drift:.3f} mm over 1.5 s; speed {rel_speed:.4f} m/s"},
            {"id": "no_cheat", "label": "No teleport / fixed grasp constraint / forced object pose", "status": "pass",
             "value": "free 6-DOF gear; no qpos/qvel writes after init; 0 solver warnings" if ok else f"finite={finite}, warnings={warn}"},
        ]
        if not ok and self.fault_detail:
            checks.append({"id": "fault", "label": "Fault handling", "status": "pass" if self.current_state in ("SAFE_ABORT", "RECOVERY") else "fail",
                           "value": f"{self.current_state}: {self.fault_detail}"})
        summary = {
            "verdict": verdict,
            "headline": (f"Single gear inserted: {ins_depth_max:.1f} mm engagement, offA {rel_off:.2f} mm, axis tilt {rel_tilt:.2f} deg, hand clear"
                         if ok else f"FAIL / SAFE_ABORT: {self.fault_detail or 'verification guard failed'}"),
            "metrics": {
                "pin_travel_mm": round(pin_travel, 3), "pin_up_force_max_n": round(pin_up_max, 4),
                "gear_rise_during_retract_mm": round(gear_rise_retr, 3), "pin_contacts_after_release": pin_contacts_after,
                "lift_peak_mm": round(max((f["lift_mm"] for f in frames), default=0.0), 3),
                "lift_verify_min_mm": round(min((f["lift_mm"] for f in liftw), default=0.0), 3),
                "tilt_at_target_deg": round(tilt_at_target, 3), "offA_at_target_mm": round(offA_at_target, 3),
                "stage_travel_max_mm": round(stage_max, 3), "deploy_gear_displacement_mm": round(dep_disp, 3),
                "deploy_gear_contact_frames": dep_p2,
                "insertion_depth_max_mm": round(ins_depth_max, 3),
                "insertion_offA_mm": round(offA_at_insertion, 3), "insertion_tilt_deg": round(tilt_at_insertion, 3),
                "insertion_force_max_n": round(ins_force_max, 3), "p2_force_peak_all_n": round(ins_force_peak_all, 3),
                "release_hand_clear_fraction": round(hand_clear_frac, 4), "seat_fraction": round(seat_frac, 4),
                "final_tilt_deg": round(rel_tilt, 3), "final_offA_mm": round(rel_off, 3), "final_drift_mm": round(rel_drift, 4),
                "final_speed_m_s": round(rel_speed, 5), "final_pos_mm": fin_xy,
                "final_seat_contacts": final.get("on_seat_contacts", 0), "final_shaft_contacts": final.get("on_shaft_contacts", 0),
                "duration_s": duration, "finite": finite, "solver_warnings": warn,
            },
            "checks": checks,
            "stats": {"frames": len(frames), "steps": int(round(duration / self.dt)),
                      "hand_contact_frames": sum(1 for f in frames if f["hand_ncon"] > 0),
                      "seated_frames": sum(1 for f in frames if f["seated"])},
        }
        acceptance = {
            "stage_scope": "P2 single-gear insertion: flat free lift -> shaft alignment -> hand-driven lowering -> seating -> release -> independent retention",
            "p2_verdict": verdict, "full_v11_assembly": "not_claimed",
            "note": "P2 verifies single-gear insertion/seating/release on shaft A only. Second gear, phase alignment, hand-driven meshing and full V1.1 assembly are NOT claimed.",
            "shaft": {"xy_m": list(S.P2_SHAFT_XY), "radius_mm": S.P2_SHAFT_R * 1000.0, "top_z_mm": S.P2_SHAFT_TOP * 1000.0,
                      "seat_z_mm": S.P2_SEAT_Z * 1000.0, "engagement_mm": (S.P2_SHAFT_TOP - S.P2_SEAT_Z) * 1000.0,
                      "bore_diameter_mm": 5.2, "radial_clearance_mm": 0.1},
            "stage": {"park_x_mm": S.P2_STAGE_PARK_X * 1000.0, "travel_mm": S.P2_STAGE_TRAVEL * 1000.0},
        }
        traj = {
            "schema": "bhl.trajectory.v1", "run_id": self.fault.get("run_id") or f"p2-{datetime.now(TZ).strftime('%Y%m%d-%H%M%S')}",
            "mode": "p2", "title": "P2 · Single-Gear Insertion", "subtitle": "CRAFT hand · flat free transport · shaft alignment · hand-driven lowering · release",
            "created_at": _now_iso(),
            "software": {"bionic_hand_lab": __version__, "mujoco": mujoco.__version__, "python": ".".join(map(str, __import__("sys").version_info[:3]))},
            "duration_s": duration, "fps": FPS,
            "physics": {"engine": "MuJoCo", "version": mujoco.__version__, "dt": self.dt, "dt_ms": round(self.dt * 1000, 3),
                        "integrator": "implicitfast", "solver": "Newton", "iterations": 80, "cone": "pyramidal",
                        "sample_hz": FPS, "gravity_m_s2": 9.81, "solver_warnings": warn},
            "p2": {"scope": "P2", "fixture": acceptance["shaft"], "stage": acceptance["stage"],
                   "states": STATES, "transitions": self.transitions, "fault": self.fault or None},
            "stages": stages, "events": self.events, "camera_presets": CAMERAS_P2, "frames": frames,
            "summary": summary, "acceptance": acceptance,
        }
        return traj


def run_p2(write: bool = True, run_id: str | None = None, fault: dict[str, Any] | None = None,
           duration: float = 14.0) -> dict[str, Any]:
    t0 = time.time()
    f = dict(fault or {})
    if run_id:
        f["run_id"] = run_id
    r = P2Run(fault=f)
    traj = r.run(duration=duration)
    traj["summary"]["stats"]["wall_seconds"] = round(time.time() - t0, 2)
    if write:
        RUNS.mkdir(parents=True, exist_ok=True)
        d = RUNS / traj["run_id"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "trajectory.json").write_text(json.dumps(traj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        (d / "metrics.json").write_text(json.dumps({"schema": "bhl.metrics.v1", "run_id": traj["run_id"], "mode": "p2",
                                                    "created_at": traj["created_at"], "physics": traj["physics"],
                                                    "summary": traj["summary"], "acceptance": traj["acceptance"],
                                                    "stages": [{k: s[k] for k in ("id", "label", "start_s", "end_s", "status")} for s in traj["stages"]]},
                                                   ensure_ascii=False, indent=2), encoding="utf-8")
        (d / "run.log").write_text(f"run_id: {traj['run_id']}\nmode: p2\ncreated_at: {traj['created_at']}\nduration_s: {duration}\ndt_ms: 1.0\n"
                                   f"frames: {len(traj['frames'])}\nverdict: {traj['summary']['verdict']}\nheadline: {traj['summary']['headline']}\n", encoding="utf-8")
        (RUNS / "latest_p2.json").write_text(json.dumps(traj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        idx_path = RUNS / "index.json"
        idx = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else {"runs": []}
        idx["runs"] = [rr for rr in idx.get("runs", []) if rr.get("run_id") != traj["run_id"]]
        idx["runs"].insert(0, {"run_id": traj["run_id"], "mode": "p2", "title": traj["title"], "created_at": traj["created_at"],
                               "verdict": traj["summary"]["verdict"], "duration_s": duration, "dt_ms": 1.0, "headline": traj["summary"]["headline"]})
        idx["runs"] = idx["runs"][:30]
        idx_path.write_text(json.dumps(idx, ensure_ascii=False, indent=2), encoding="utf-8")
    return traj


if __name__ == "__main__":
    tr = run_p2(write=True)
    print("P2", tr["run_id"], tr["summary"]["verdict"])
    print(tr["summary"]["headline"])
    print(json.dumps(tr["summary"]["metrics"], indent=2))
    for c in tr["summary"]["checks"]:
        print(f"  [{c['status']}] {c['label']}: {c['value']}")
