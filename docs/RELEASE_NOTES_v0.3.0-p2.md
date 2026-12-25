# Bionic Hand Lab v0.3.0-p2 — Release Notes

**Author / maintainer:** Lei Meng · evangel2022@163.com  
**Date:** 2026-12-25 (Asia/Shanghai)  
**Status:** release candidate package prepared locally; **no git commit, tag, push, GitHub Release or public upload performed.**

## What this release is

`0.3.0-p2` adds **P2 single-gear alignment, axial insertion, seating and release** on top of the frozen P1.5 / P0 / P1 work.

- **P1.5 PASS** (preserved): retractable locating pin, hand-only free lift, free transport hold; 20/20, 5/5 faults.
- **P2 PASS (single gear)**: flat free lift → transport over shaft A → contact-free 30 mm stage deployment → hand-driven 8.5 mm insertion on Ø5.0 mm tapered shaft → seating → finger release → independent retention; **20/20**, **5/5 faults**.
- **P3 NOT ACHIEVED**, **P4 NOT EXECUTED**, **full V1.1 FAIL**; project verdict **PARTIAL**.

## Headline P2 numbers (production run `p2-20261225-201808`, 14.0 s, 841 frames)

| Metric | Value |
|---|---|
| Free lift peak / verify min | 11.589 mm / 11.156 mm |
| Target offset / axis tilt | 0.062 mm / 7.95° |
| Stage travel / gear contact frames during deploy | 30.038 mm / 0 |
| Insertion depth | 8.50 mm |
| Final offset / axis tilt | 0.067 mm / 0.00° |
| Hand clear / final seat contacts | 100 % / 120 |
| Drift / max speed over 1.5 s | 0.000 mm / 0.008 m/s |
| Formal / faults | 20/20 / 5/5 detected → SAFE_ABORT |

## Package contents

- Source: `simulation/`, `tests/`, `tools/`, `scripts/`, `web/src`, `web/dist`, `assets/`, `web/public`.
- Evidence: `runs/` (all recorded runs incl. `latest_p2.json`), `experiments/` (P2 formal/failures/geometry, P3 reach probe, historical P0/P1/P1.5), `docs/` (reports, media, licenses).
- Bilingual README: `README.md`, `README.zh-CN.md`; `NOTICE`, `LICENSE`, `docs/LICENSE`, `assets/LICENSES.md`, `docs/THIRD_PARTY_LICENSES.md`.
- `SHA256SUMS.txt` — SHA-256 for every regular file in the package; verify from the extracted package root:

```powershell
Get-Content SHA256SUMS.txt | ForEach-Object {
  $h, $p = $_ -split '  ', 2
  if ((Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash.ToLower() -ne $h) { Write-Host "MISMATCH $p" }
}
```

- Python `.venv/` and `web/node_modules/` are **not** in the release archive; install them with `scripts/setup.ps1` / `pip install -r requirements.txt` (internet required for those installs).
- `captures/` (working screenshots/video frames) is not archived; final selected media are in `docs/media/`.

## Quick start (from extracted package root)

```powershell
.\scripts\setup.ps1
.\scripts\serve.ps1        # http://127.0.0.1:8765
```

Or with Python already available: `python -m simulation.server` after installing `requirements.txt`. Run tests with `python -m pytest tests -q` (**66 passed**).

## Media

- `docs/media/p2-demo.mp4` — P2 demo (intro + ≈39 s body + outro, 15 fps UI capture of recorded 60 Hz states; hardware GPU).
- `docs/media/p2-poster.jpg`, P2 stills listed in `docs/media/README.md`; P1.5/P0/P1 media preserved.
- **No full V1.1 video** exists (P3/P4 not achieved); no P3/P4 UI modes exist.

## Known limitations / requires reservation

1. P2 is one 17T gear on one shaft; no second gear, 48 mm two-shaft assembly, phase alignment, lock or hand-driven meshing.
2. P2 uses a disclosed 80 g active horizontal stage to position the shaft/seat; it makes zero gear contact during deployment. A strict “fixed shaft at all times” reading is a valid reservation.
3. P2's flat grasp differs from P1.5's tilted carry; both are contact grasps, but not identical.
4. Simulation parameters (pin μ = 0.005, seat/shaft friction, stiffness, 1 ms step) are not hardware-identified. Deterministic 20/20 is fixed-input repeatability, not statistical robustness.
5. P3 reach probe (`experiments/p3_reach_analysis.json`) is coarse analysis only and does not prove impossibility or feasibility.
6. P3.1 experimental scene (elevated nest2/pin2, 31T free body, shaft B at 48 mm, stage B) and rim/hub grasp screens are included as negative evidence only (`experiments/p3_scene_attempts.json`, `p3_angle_sensitivity.json`, `p3_pin2_sensitivity.json`): no robust 31T grasp/lift (grasp is chaotic across model/process perturbations), no P3 run, not wired into UI.
7. No git commit/tag/push/Release. Git has no commits; all files are uncommitted. Remote `https://github.com/evangel2022/Bionic-Hand-Lab.git` returned 404 when checked; publication is not done.

## Licenses & attribution

Project code Apache-2.0; docs CC BY 4.0; CRAFT Hand MIT (© 2026 Leo Lin); Poly Haven CC0. See `LICENSE`, `NOTICE`, `docs/THIRD_PARTY_LICENSES.md`, `assets/LICENSES.md`.

**Contact:** Lei Meng · evangel2022@163.com
