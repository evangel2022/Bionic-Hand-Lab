"""Lightweight delivery audit: required files, markdown links, manifest hashes, honesty flags."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED = [
    "README.md", "README.zh-CN.md", "NOTICE", "docs/THIRD_PARTY_LICENSES.md", "LICENSE", "docs/LICENSE", "requirements.txt",
    "assets/manifest.json", "assets/LICENSES.md", "assets/gallery/index.html",
    "assets/hand/CRAFT-hand-MJCF/LICENSE", "assets/hand/craft_hand_sim.xml", "assets/hand/hand_poses.json",
    "assets/hand/hand_structure.json", "assets/hand/hand_collision_proxies.json",
    "assets/gears/gear_spec.json", "assets/gears/gear_z17.glb", "assets/gears/gear_z31.glb",
    "assets/gears/gear_geometry_verification.png",
    "docs/ASSET_SELECTION_REPORT.md", "docs/VISUAL_QUALITY_REPORT.md",
    "docs/ROBOT_HAND_MECHANICAL_DESIGN.md", "docs/GEAR_GEOMETRY_AUDIT.md",
    "docs/GEAR_COLLISION_DESIGN.md", "docs/HAND_COLLISION_PROXY.md", "docs/P0_PHYSICS_REPORT.md",
    "docs/ACCEPTANCE_REPORT.md", "docs/EXPERIMENT_LOG.md", "docs/DATA_CONTRACT.md",
    "docs/CONTROL_ARCHITECTURE.md",
    "docs/P1_5_REPORT.md",
    "docs/P2_REPORT.md", "docs/P3_REPORT.md", "docs/P4_REPORT.md",
    "docs/V1_1_FINAL_ACCEPTANCE.md", "docs/PHYSICS_AUTHENTICITY_REPORT.md",
    "docs/FAULT_RECOVERY_REPORT.md", "docs/ROBUSTNESS_REPORT.md",
    "docs/media/README.md", "docs/media/bionic-hand-lab-demo.mp4",
    "docs/media/ui-meshing-1440.png", "docs/media/ui-dexterity-1440.png", "docs/media/ui-evidence-1440.png",
    "docs/media/p15-demo.mp4", "docs/media/p15-poster.jpg",
    "docs/media/p15-grasp-pin-extended-1440.png", "docs/media/p15-pin-retracting-1440.png",
    "docs/media/p15-pin-retracted-1440.png", "docs/media/p15-free-lift-1440.png",
    "docs/media/p15-transport-hold-1440.png", "docs/media/p15-evidence-1440.png",
    "docs/media/p15-evidence-geometry-1440.png", "docs/media/p15-evidence-20trials-1440.png",
    "docs/media/p15-evidence-faults-1440.png", "docs/media/p15-evidence-p01-fail-1440.png",
    "docs/media/p2-demo.mp4", "docs/media/p2-poster.jpg", "docs/media/p2-final-1440.png",
    "docs/media/p2-insertion-1440.png", "docs/media/p2-evidence-1440.png", "docs/media/p2-flat-lift-1440.png",
    "release/Bionic-Hand-Lab-v0.3.0-p2.zip", "release/README.md", "release/SHA256SUMS.txt", "SHA256SUMS.txt",
    "docs/GIT_CHANGES.md", "docs/RELEASE_NOTES_v0.3.0-p2.md",
    "runs/latest_meshing.json", "runs/latest_dexterity.json", "runs/analysis_summary.json", "runs/index.json",
    "experiments/timestep_study.json", "experiments/timestep_study.csv",
    "experiments/free_lift_attempt.json", "experiments/recovery_study.json",
    "experiments/experimental_study.json", "experiments/hand_robustness.csv", "experiments/meshing_load_sweep.csv",
    "experiments/nest_variant_attempt.json",
    "experiments/p15_geometry.json", "experiments/p15_formal_20.json", "experiments/p15_formal_20.csv", "experiments/p15_failures.json",
    "experiments/p2_geometry.json", "experiments/p2_formal_20.json", "experiments/p2_formal_20.csv", "experiments/p2_failures.json",
    "experiments/p3_reach_analysis.json",
    "experiments/p3_scene_attempts.json", "experiments/p3_grasp_ik.json", "experiments/p3_grasp_search.json",
    "experiments/p3_hub_ik.json", "experiments/p3_hub_dyn.json", "experiments/p3_angle_sensitivity.json", "experiments/p3_pin2_sensitivity.json", "experiments/p3_partial_close.json", "tools/p3_partial_close.py", "tests/test_p3.py",
    "tools/p3_grasp_ik.py", "tools/p3_grasp_search.py", "tools/p3_hub_ik.py", "tools/p3_hub_dyn.py",
    "simulation/scene.py", "simulation/runner.py", "simulation/server.py", "simulation/timestep_study.py",
    "simulation/planner.py", "simulation/free_lift_study.py", "simulation/recovery_study.py", "simulation/experimental_study.py",
    "simulation/p15.py", "simulation/p15_formal.py", "simulation/p15_failures.py", "simulation/p15_geometry.py",
    "simulation/p2.py", "simulation/p2_formal.py", "simulation/p2_failures.py", "simulation/p2_geometry.py", "simulation/p3_reach.py",
    "tests/test_p15.py", "tests/test_p2.py",
    "runs/latest_p15.json",
    "runs/latest_p2.json",
    "tools/capture_p15.cjs", "tools/make_p15_cards.py", "tools/encode_p15_video.py",
    "web/dist/index.html", "scripts/run_all.ps1", "scripts/setup.ps1", "scripts/serve.ps1",
]

MD_LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


def audit_md():
    missing = []
    files = [ROOT / "README.md", ROOT / "README.zh-CN.md", ROOT / "NOTICE"] + sorted((ROOT / "docs").glob("*.md")) + [ROOT / "docs/media/README.md"]
    for f in files:
        if not f.exists():
            continue
        text = f.read_text(encoding="utf-8")
        for m in MD_LINK.finditer(text):
            href = m.group(1).strip().strip("<>").split("#")[0]
            if not href or href.startswith(("http://", "https://", "mailto:")):
                continue
            target = (f.parent / href).resolve()
            if not target.exists():
                missing.append((f.relative_to(ROOT).as_posix(), href))
    return missing


def audit_manifest():
    m = json.loads((ROOT / "assets/manifest.json").read_text(encoding="utf-8"))
    bad = []
    n = 0
    # manifest structure: assets[] or files map; discover dict entries carrying sha256 + local path
    def walk(x):
        nonlocal n
        if isinstance(x, dict):
            sha = x.get("sha256") or x.get("sha256_hex")
            path = x.get("path") or x.get("local_path") or x.get("file")
            if sha and path and isinstance(path, str) and not path.startswith("http"):
                p = ROOT / path
                if not p.exists():
                    bad.append((path, "missing"))
                else:
                    h = hashlib.sha256(p.read_bytes()).hexdigest()
                    if h.lower() != str(sha).lower():
                        bad.append((path, "sha256 mismatch"))
                    else:
                        n += 1
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(m)
    return n, bad


def main():
    errors = []
    for rel in REQUIRED:
        if not (ROOT / rel).exists():
            errors.append(f"missing required: {rel}")
    missing_links = audit_md()
    for f, href in missing_links:
        errors.append(f"broken link in {f}: {href}")
    n_hash, bad_hash = audit_manifest()
    for p, why in bad_hash:
        errors.append(f"manifest {why}: {p}")
    # honesty flags
    for p in ("README.md", "README.zh-CN.md", "docs/ACCEPTANCE_REPORT.md", "docs/V1_1_FINAL_ACCEPTANCE.md"):
        t = (ROOT / p).read_text(encoding="utf-8")
        if "FAIL" not in t or ("not achieved" not in t.lower() and "未实现" not in t):
            errors.append(f"honesty flag missing in {p}")
    meta = None
    print(f"required files: {len(REQUIRED) - sum(1 for e in errors if e.startswith('missing required'))}/{len(REQUIRED)}")
    print(f"markdown links checked: {len(missing_links)} broken")
    print(f"manifest hashes verified: {n_hash}; invalid: {len(bad_hash)}")
    if errors:
        print("\nERRORS:")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    print("delivery audit: OK")


if __name__ == "__main__":
    main()



