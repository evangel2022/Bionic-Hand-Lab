"""P1.5 failure-detection and safe-exit validation (five scripted fault scenarios)."""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

from . import p15, scene as S

ROOT = S.ROOT
OUT = ROOT / "experiments" / "p15_failures.json"
TZ = timezone(timedelta(hours=8))

CASES = [
    {"id": "grasp_failure", "label": "抓取失败 (grasp below guard)",
     "fault": {"kind": "grasp_low_gain", "kp": 0.1},
     "expected_code": "GRASP_VERIFY_FAILED", "must_not_retract": True,
     "description": "Hand servo gains detuned to kp=0.1 N·m/rad. Grasp/lift does not form; VERIFY_GRASP fails; pin command must never be sent."},
    {"id": "pin_retract_failure", "label": "定位销回缩失败 (retract command lost)",
     "fault": {"kind": "pin_command_lost"},
     "expected_code": "PIN_RELEASE_VERIFY_FAILED", "must_not_retract": True,
     "description": "Retract command channel dead: the pin servo holds its extended position. VERIFY_PIN_RELEASE fails on stroke; safe abort."},
    {"id": "abnormal_pin_contact", "label": "回缩时异常接触 (high-friction pin drag)",
     "fault": {"kind": "pin_friction", "mu": 0.25},
     "expected_code": "ABNORMAL_PIN_CONTACT", "must_not_retract": False,
     "description": "Pin contact friction raised to mu=0.25 (priority contact). During retraction, upward pin force/drag exceeds the guard; abort at retract."},
    {"id": "lift_failure", "label": "抬升超时/抓取不足 (grip force lost at lift)",
     "fault": {"kind": "lift_weak"},
     "expected_code": "FREE_LIFT_VERIFY_FAILED", "must_not_retract": False,
     "description": "Hand actuator force limits collapse at LIFT start (grip-loss fault). Pin released correctly; free-lift guard fails; RECOVERY then SAFE_ABORT."},
    {"id": "transport_grip_loss", "label": "自由搬运中抓取丢失 (grip force lost in transport)",
     "fault": {"kind": "transport_grip_loss"},
     "expected_code": "TRANSPORT_GRIP_LOST", "must_not_retract": False,
     "description": "Hand actuator force limits collapse at FREE_TRANSPORT start. Transport monitor detects contact-force/lift loss; RECOVERY then SAFE_ABORT."},
]


def main() -> dict:
    t0 = time.time()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    records = []
    for c in CASES:
        tr = p15.run_p15(write=False, run_id=f"p15-fault-{c['id']}", fault=c["fault"])
        s = tr["summary"]
        m = s["metrics"]
        transitions = tr["p15"]["transitions"]
        states = [x["state"] for x in transitions]
        terminal = states[-1] if states else "?"
        reason = s["headline"]
        detected = bool(s["verdict"] == "fail" and c["expected_code"] in reason)
        safe = bool(terminal == "SAFE_ABORT")
        pin_never = bool(m["pin_travel_mm"] < 0.5)
        retract_cmd_sent = any(f["pin"]["ctrl_mm"] < -0.2 for f in tr["frames"])
        no_false_success = bool(s["verdict"] == "fail" and tr["acceptance"]["p15_verdict"] == "fail")
        ok = bool(detected and safe and no_false_success and (pin_never if c["must_not_retract"] else True))
        rec = {
            "id": c["id"], "label": c["label"], "description": c["description"],
            "injected_fault": c["fault"], "expected_code": c["expected_code"],
            "run_id": "p15-fault-" + c["id"], "verdict": s["verdict"], "headline": reason,
            "detected": detected, "terminal_state": terminal, "safe_exit": safe,
            "no_false_success": no_false_success,
            "retract_command_sent": retract_cmd_sent, "pin_travel_mm": m["pin_travel_mm"],
            "pin_top_min_mm": m["pin_top_min_mm"], "lift_peak_mm": m["lift_peak_mm"],
            "pin_contacts_after_release": m["pin_contacts_after_release"],
            "state_path": states, "failure_reason": reason,
            "frames": len(tr["frames"]),
            "final_pos_mm": m["final_pos_mm"], "finite": m["finite"], "solver_warnings": m["solver_warnings"],
            "pass": ok,
        }
        records.append(rec)
        print(f"{c['id']:24s} -> detected={detected} terminal={terminal} pass={ok} | {reason[:110]}")
    doc = {
        "schema": "bhl.p15_failures.v1",
        "created_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "note": (
            "Five fault-injection runs exercise the same production state machine and guards. Faults alter model/controller "
            "parameters only (gains, pin command channel, pin contact friction, actuator force limit); no object state is written. "
            "None of these are counted as formal success trials. Detection must be followed by RECOVERY and/or SAFE_ABORT."
        ),
        "summary": {
            "total": len(records),
            "detected": sum(1 for r in records if r["detected"]),
            "safe_exit": sum(1 for r in records if r["safe_exit"]),
            "pass": sum(1 for r in records if r["pass"]),
            "all_pass": all(r["pass"] for r in records),
            "no_false_success": all(r["no_false_success"] for r in records),
        },
        "cases": records,
        "wall_seconds": round(time.time() - t0, 2),
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(doc["summary"], "wall", doc["wall_seconds"], "s")
    return doc


if __name__ == "__main__":
    main()
