# Bionic Hand Lab v1.1.0 — Independent Consumer Install & Runtime Test

**Date:** 2026-12-25 (Asia/Shanghai) · **Tester / engine:** DSH  
**Artifact under test:** original `Bionic-Hand-Lab-v1.1.0.zip` — SHA-256 `31717303470f10fa4eb82edb9668ded4b8ca4665e1d6b072546a02c8a6108697`, 230,005,504 bytes  
**Result:** **PASS** — 10/10 runtime checks, full 72.7 s real-time playback, Chinese UI, legacy viewer, video/asset serving, stop & restart.  
Raw: `reports/v1_1_0/clean_install_env.json`, `clean_install_playback.json`, `clean_install_test.json`, `clean_install_playback_final.png`, `clean_install_zh.png`.

## 1. Environment

- Windows 11 (`Windows-11-10.0.26100-SP0` / build reported by Python `platform`), Python 3.14.4, Chrome 160 headless (Playwright-core, hardware GPU ANGLE/D3D11).
- **Clean temp directory** outside the repository: `<CLEAN_TEMP>\Bionic-Hand-Lab-v1.1.0`.
- Zip extracted directly from the release artifact; **no dev workspace files** used for the package; no `.venv`, no `node_modules` in ZIP; **Node.js not used** by the consumer quickstart.
- Network used only for Python dependency installation (`pip`, mirror selected as noted below).

## 2. Steps & results

| Step | Action | Result |
|---:|---|---|
| 1 | Extract consumer ZIP to clean temp dir | 541 files, 272.8 MB; no preinstalled venv/node_modules |
| 2 | Run actual `scripts\quickstart.ps1` from extracted package (default PyPI) | `.venv` created; install began; `scipy` 37.3 MB download was ~25 kB/s; harness stopped waiting after 6 min → **interrupted partial venv** |
| 3 | Re-ran quickstart immediately | Server attempted to start but failed: `ModuleNotFoundError: No module named 'fastapi'` because quickstart only checks `.venv\python.exe` presence. **Observed edge case.** |
| 4 | Removed incomplete temp `.venv`; set `PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple`; reran actual quickstart | `.venv` + all requirements installed; server started on 8765; browser auto-open attempted; `/api/health` OK |
| 5 | Playwright boot check | real dynamic hand, 2 gear GLBs, HDRI, 5 decor assets, 0 errors; version 1.1.0; `PRESET ANIMATION · NOT PHYSICS-VERIFIED` visible |
| 6 | **Full real-time playback** from 0 s | reached FINAL at **72.0 s** in **72.7 s wall time**; 12/12 stages; `playing=false`; screenshot `clean_install_playback_final.png` |
| 7 | Key telemetry at 48 s | insertion 8.50 mm; phase LOCKED · 0.00° |
| 8 | Chinese UI | `lang=zh`, ATTITUDE→RELEASE stage text Chinese; screenshot `clean_install_zh.png` |
| 9 | Legacy app + API | `/` loads legacy four-mode viewer; `/api/meta` = meshing, dexterity, p15, p2; verdict FAIL (physics baseline preserved) |
| 10 | Media & assets | promo film served with Content-Length **45,030,190**; real 31T gear served; no console/page errors |
| 11 | Stop & verify down | server on 8765 stopped; health request fails |
| 12 | Restart quickstart (existing `.venv`) | health OK; `/animation/` 200; `v1.1.0` present; second launch reuses venv and starts quickly |

**UI/runtime checks: 10/10 pass.**

## 3. Findings & guidance

1. **Install network dependency:** default PyPI was very slow in this environment for `scipy` (37.3 MB). A PyPI mirror (`PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple`) completed installation quickly. The consumer package works offline at runtime; only first-time `pip install` needs network (or a local wheel cache / prebuilt venv).
2. **Interrupted first install:** if pip is interrupted, `.venv` may remain partially installed; quickstart does not re-check imports and starts the server, showing `ModuleNotFoundError`. **Recovery:** delete the extracted `.venv` folder and run quickstart again (as done in this test). This is a known limitation of the original v1.1.0 ZIP's quickstart; the accepted ZIP was **not overwritten**. Recommended future improvement: quickstart verifies `import fastapi` and repairs/reinstalls; or ship a minimal `requirements-demo.txt` (only fastapi/uvicorn are needed to view the prebuilt showcase).
3. **No Node.js needed:** package contains prebuilt `animation/dist` and `web/dist`; quickstart invokes only Python.
4. **Platform scope:** tested on Windows 11 / Python 3.14.4 / Chrome 160. Linux/macOS and other browsers are not certified; the Python server and assets are platform-neutral in principle but `quickstart.ps1/.bat` are PowerShell/Windows scripts.
5. **Legacy viewer:** included with runs/experiments; `/` and `/api/meta` verified. Some historical media links may point to files intentionally not duplicated in the consumer package; v1.1.0 showcase links and media are complete.

## 4. Conclusion

**Independent consumer installation & runtime test: PASS** — with the disclosed first-install/network note. The original v1.1.0 consumer ZIP is runnable standalone on Windows with Python 3.11+ and a WebGL2 browser.

*(Temporary extracted directory and its `.venv` were removed after the test; evidence is stored in `reports/v1_1_0/`.)*
