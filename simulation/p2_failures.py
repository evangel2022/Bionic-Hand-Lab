"""P2 failure-detection and safe-exit validation (five fault scenarios)."""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

from . import p2, scene as S

ROOT = S.ROOT
OUT = ROOT / "experiments" / "p2_failures.json"
TZ = timezone(timedelta(hours=8))

CASES = [
    {"id": "grasp_failure", "label": "抓取失败 (grasp below guard)", "fault": {"kind": "grasp_low_gain", "kp": 0.1},
     "expected_code": "P2_GRASP_VERIFY_FAILED", "must_not_retract": True,
     "description": "Hand gains detuned to kp=0.1; VERIFY_GRASP fails; pin command never sent."},
    {"id": "alignment_failure", "label": "对准失败 (incomplete flat transport)", "fault": {"kind": "transport_short"},
     "expected_code": "P2_TRANSPORT_ALIGNMENT_FAILED", "must_not_retract": False,
     "description": "Transport index extension not applied; gear remains ~2.9 mm off shaft A (>1.0 mm guard); abort before stage deployment/insertion."},
    {"id": "stage_deploy_failure", "label": "工装部署失败 (stage drive jam)", "fault": {"kind": "stage_jam"},
     "expected_code": "P2_STAGE_DEPLOY_FAILED", "must_not_retract": False,
     "description": "Stage actuator force limited to 3 mN; stage stalls at ~2 mm (<29.5 mm guard); abort before insertion."},
    {"id": "lift_failure", "label": "抬升失败 (grip force collapse at lift)", "fault": {"kind": "lift_weak"},
     "expected_code": "P2_FREE_LIFT_VERIFY_FAILED", "must_not_retract": False,
     "description": "Hand force limit collapses at FIRST_GEAR_FREE_LIFT; flat lift guard fails; safe abort."},
    {"id": "insertion_failure", "label": "插入失败 (grip force collapse at insertion)", "fault": {"kind": "insertion_slip"},
     "expected_code": "P2_INSERTION_VERIFY_FAILED", "must_not_retract": False,
     "description": "Hand force limit collapses at insertion; gear cannot be lowered onto shaft; insertion guard fails; safe abort."},
]


def main() -> dict:
    t0 = time.time()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    records = []
    for c in CASES:
        tr = p2.run_p2(write=False, run_id=f"p2-fault-{c['id']}", fault=c["fault"])
        s = tr["summary"]; m = s["metrics"]; trs = tr["p2"]["transitions"]
        states = [x["state"] for x in trs]
        terminal = states[-1] if states else "?"
        reason = s["headline"]
        detected = bool(s["verdict"] == "fail" and c["expected_code"] in reason)
        safe = bool(terminal == "SAFE_ABORT")
        no_false = bool(s["verdict"] == "fail" and tr["acceptance"]["p2_verdict"] == "fail")
        pin_never = bool(m["pin_travel_mm"] < 0.5)
        retract_cmd = any(f["pin"]["travel_mm"] > 0.3 for f in tr["frames"])
        reached_success = "P2_SUCCESS" in states
        ok = bool(detected and safe and no_false and not reached_success and (pin_never and not retract_cmd if c["must_not_retract"] else True))
        rec = {
            "id": c["id"], "label": c["label"], "description": c["description"], "injected_fault": c["fault"],
            "expected_code": c["expected_code"], "run_id": "p2-fault-" + c["id"], "verdict": s["verdict"],
            "headline": reason, "detected": detected, "terminal_state": terminal, "safe_exit": safe,
            "no_false_success": no_false, "retract_command_sent": retract_cmd, "pin_travel_mm": m["pin_travel_mm"],
            "stage_travel_max_mm": m["stage_travel_max_mm"], "offA_at_target_mm": m["offA_at_target_mm"],
            "insertion_depth_max_mm": m["insertion_depth_max_mm"], "release_hand_clear_fraction": m["release_hand_clear_fraction"],
            "state_path": states, "failure_reason": reason, "frames": len(tr["frames"]),
            "final_pos_mm": m["final_pos_mm"], "finite": m["finite"], "solver_warnings": m["solver_warnings"], "pass": ok,
        }
        records.append(rec)
        print(f"{c['id']:22s} -> detected={detected} terminal={terminal} pass={ok} | {reason[:110]}")
    doc = {
        "schema": "bhl.p2_failures.v1",
        "created_at": datetime.now(TZ).isoformat(timespec="seconds"),
        "note": "Five fault-injection runs exercise the production P2 state machine. Faults alter controller/model parameters only; no object state writes. No fault run counts as a formal success.",
        "summary": {"total": len(records), "detected": sum(1 for r in records if r["detected"]),
                    "safe_exit": sum(1 for r in records if r["safe_exit"]), "pass": sum(1 for r in records if r["pass"]),
                    "all_pass": all(r["pass"] for r in records), "no_false_success": all(r["no_false_success"] for r in records)},
        "cases": records, "wall_seconds": round(time.time() - t0, 2),
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(doc["summary"], "wall", doc["wall_seconds"], "s")
    return doc


if __name__ == "__main__":
    main()
