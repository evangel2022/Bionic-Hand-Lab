# Media — screenshots and demo video

All images and video here are captures of the shipped Three.js UI populated from the recorded MuJoCo trajectories (`runs/latest_meshing.json`, `runs/latest_dexterity.json`, `runs/latest_p15.json`, `runs/latest_p2.json`). Nothing was staged by editing object poses. P1.5 captures use the frozen `0.2.0-p15` build; P2 captures use the frozen `0.3.0-p2` build (`index-B4tjb2Vu.js`); the P0/P1 stills/video were captured earlier from the frozen P0/P1 build and are preserved.

## Delivered files

| File | Content |
|---|---|
| `ui-meshing-1440.png` | Transmission Verification, Gear Mesh camera at 1440×900 (17T pinion + 31T bronze gear, live telemetry) |
| `ui-meshing-overview-1440.png` | Whole workcell overview: rig, hand, tooling plate and Poly Haven decor |
| `ui-dexterity-1440.png` | Hand Dexterity Test, Grasp Close-up at hold (t = 3.4 s, lift 6.90 mm, gear + thumb pad + finger pads visible) |
| `ui-dexterity-front-1440.png` | Hand Dexterity Test, Front Detail (gear lifted above the arbor, pads and hand behind) |
| `ui-dexterity-overview-1440.png` | Hand Dexterity Test, workcell overview during hold; partial verdict and telemetry visible |
| `ui-evidence-1440.png` | Evidence & Acceptance panel — full V1.1 assembly FAIL, passed / not-achieved lists |
| `ui-dexterity-1280.png` | 1280×720 responsive check |
| `ui-meshing-1280.png` | 1280×720 responsive check (Gear Mesh) |
| `poster.jpg` | Poster frame extracted from the video (hand grasp close-up) |
| `bionic-hand-lab-demo.mp4` | ≈47 s P0/P1 demo: title card → transmission verification → hand contact/arbor lift → evidence panel → outro card. **Not a full assembly video.** |

### P1.5 · Retractable locating pin

| File | Content |
|---|---|
| `p15-grasp-pin-extended-1440.png` | Grasp verified at t = 3.70 s; pin still extended (top 27.98 mm), thumb-back opposing grasp |
| `p15-pin-retracting-1440.png` | Pin mid-retract t = 4.10 s: travel 6.61 mm, top 21.41 mm; gear still held by fingers |
| `p15-pin-retracted-1440.png` | Pin fully retracted t = 4.45 s: travel 12.01 mm, top 15.99 mm; gear held above annular guide ring |
| `p15-free-lift-1440.png` | Hand-only free lift peak t = 5.62 s: 14.83 mm, pin clearance 13.59 mm |
| `p15-overview-lift-1440.png` | Workcell overview at free-lift peak, pin retracted, target ring visible |
| `p15-overview-grasp-1440.png` | Workcell overview at grasp / pin extended |
| `p15-transport-hold-1440.png` | Free transport hold at fixed transfer zone t = 10.2 s: target error 3.10 mm, 0 fixture contacts |
| `p15-overview-hold-1440.png` | Workcell overview at target hold |
| `p15-evidence-1440.png` | P1.5 Evidence tab — PASS for fixture recovery / free lift / transport hold; explicit full-V1.1 FAIL scope banner |
| `p15-evidence-geometry-1440.png` | Evidence scrolled: 11 checks, geometry before → after → measured table, pin-force analysis |
| `p15-evidence-20trials-1440.png` | Evidence scrolled: formal 20/20 table and fault-handling summary |
| `p15-evidence-faults-1440.png` | Evidence scrolled: 5/5 fault cases, limits, source links |
| `p15-evidence-p01-fail-1440.png` | P0/P1 tab inside the evidence modal — preserved historical FAIL evidence |
| `p15-overview-1280.png`, `p15-hold-1280.png`, `p15-evidence-1280.png` | 1280×720 responsive checks (P1.5) |
| `p15-about-1440.png` | About panel with P1.5 asset/credit update |
| `p15-demo.mp4` | **47.8 s P1.5 demo** (title 3.6 s → 39 s UI body → outro 5.2 s): pin extended → verified grasp → pin retract → pin released/held → hand-only free lift → free transport → target hold → P1.5 evidence sections → outro. **Not an insertion / full-assembly video.** |
| `p15-poster.jpg` | Poster frame from the stable target hold close-up |

## Capture method

`tools/capture_media.cjs` uses the locally installed `playwright-core` with system Google Chrome (headless, ANGLE/D3D11 on the local NVIDIA RTX 5050) against `http://127.0.0.1:8765`. It waits for `body[data-ready="1"]` **and** the `#boot` veil to be hidden, drives the UI through `window.__BHL__` / URL query state, captures the PNGs, then records the video as a deterministic sequence of UI frames at 15 fps. (Forcing SwiftShader is supported as a fallback but is ~35× slower per frame and was only used for early layout QA.)

`tools/encode_video.py` encodes the captured sequence with the bundled `imageio-ffmpeg`, prepends the static intro card, appends the outro card, concatenates at 1440×900 / 15 fps, and extracts the poster. Intro/outro artwork is produced by `tools/make_video_cards.py` (Pillow).

**P1.5:** `tools/capture_p15.cjs` captures P1.5 stills/video from the frozen build using the same hooks (hardware GPU, 15 fps, 585 frames for 39 s). `tools/make_p15_cards.py` produces `captures/cards_p15/{intro,outro}.png`; `tools/encode_p15_video.py` encodes `docs/media/p15-demo.mp4` (47.8 s, 1440×900, 15 fps, H.264, silent) and `p15-poster.jpg`. P1.5 stills were captured by the web QA tool (`web/tools/screenshots.mjs`) and copied here; `p15-` stills come from the frozen 19:03:08 build.

The body of the video is a screen capture of the real UI. It is not a hand-animated or pre-rendered 3D sequence. The evidence modal and the dexterity `partial` labels are included without cuts or masking. The intro and outro are static title/evidence cards; no scene content is fabricated or altered.

## Re-capture

```powershell
# server running at http://127.0.0.1:8765
.\.venv\Scripts\python.exe tools\make_video_cards.py
node tools\capture_media.cjs --stills
node tools\capture_media.cjs --video
.\.venv\Scripts\python.exe tools\encode_video.py

# P1.5
.\.venv\Scripts\python.exe tools\make_p15_cards.py
node tools\capture_p15.cjs --video
.\.venv\Scripts\python.exe tools\encode_p15_video.py
```

## Final media checksums (SHA-256)

**P0/P1 build** (old P0/P1 stills + `bionic-hand-lab-demo.mp4`, 2026-12-25 13:56:12): `web/dist/index.html` SHA-256 `9d62bf3c3d006a1f81978534d599bfcb6e2dbaf5a2c4ff00acad2c71f1d83602`, `/app/index-CtwlvA5R.js`; these files are superseded in `web/dist` but the historical P0/P1 captures remain valid for that recorded build.

**P1.5 build** (all `p15-*` stills + `p15-demo.mp4`): `web/dist/index.html` SHA-256 `38ca5fc942605d3c549ee664ff58394d6fe0915f4b2d00e8e281c8f7a02b2b4f` (Vite build 2026-12-25 19:03:08; `/app/index-C19MbFQx.js` SHA-256 `115bb2e99e1f4d969256664d97cef64093cd7328fc770c49092de968922eb062`, `/app/style-hYC2AFfQ.css` SHA-256 `62cec8838bc335560f8012ac13ddc69edd5326a9d88be6453f3de4128e7284ad`, `/app/three-CB42-Vfn.js` SHA-256 `d1a8aaa517eaabb944882e7a36132311b8740f00282ebd1af96a89fce151348e`).

| File | SHA-256 |
|---|---|
| `bionic-hand-lab-demo.mp4` | `7e740bfc5349daf3461144ff218e87451c7a5b2ce834e5fcdf88dd9e3f2cd9b7` |
| `poster.jpg` | `d07a968c5f1951eda66e4e3493be828d32fd68e68f69347583c3f2b5a80927ce` |
| `ui-dexterity-1280.png` | `24eb04d1c772b66534ef282bc98e888ddae778273e32426d5dca0cc4e69ffb40` |
| `ui-dexterity-1440.png` | `6f53ed0d4764e85bf0973f29ba669859d54874843df4b46897a566e89e0730d9` |
| `ui-dexterity-front-1440.png` | `570196d3539b6b74aeafa09221df0578e78c1e23f3dc4ca2d801a3361d79f9ab` |
| `ui-dexterity-overview-1440.png` | `531e0f521d79339d4b6a9ce112a816a80ef80818472560e931cbcc72c3b5bcc2` |
| `ui-evidence-1440.png` | `2dedd412e8d36bb1ec8eded566453d123c94a074df4a3ee1fe503ea8b0eed089` |
| `ui-meshing-1280.png` | `8801b738ba1884f1c07478a8640ba6fdaad7d6c81a8a3681519211017b79c02b` |
| `ui-meshing-1440.png` | `9356003f802de0762afacb9e0fc3a4822c1717cd6909bb90fa3a9e1aea0c45c7` |
| `ui-meshing-overview-1440.png` | `69ded60e54c91684ef0ce2e1858ff87605192b231ca28914b05b7ae14fc90b96` |

### P1.5 media checksums

| File | SHA-256 |
|---|---|
| `p15-demo.mp4` | `1f169f231a34b1dbf36628e114ad0a63a985cd463febb1ef320b9856eaab1331` |
| `p15-poster.jpg` | `48afc7f62dc67bc5dc21079ddb80d2a64830617eb61259d905bec4f6ff6989cc` |
| `p15-grasp-pin-extended-1440.png` | `e1b8ded230e2bace8a369cd3ee285839c7a9e6cd31b16ac65426c8e239c78da4` |
| `p15-pin-retracting-1440.png` | `73737d54c285b215b7061546d4725bee6f4b9c40ab337d21cc2cf2a0182b4a2f` |
| `p15-pin-retracted-1440.png` | `626f59bce8960505df8949138047b79a299d8210e4b1f85b6b666a81b7266221` |
| `p15-free-lift-1440.png` | `38acb5676d9b51f8010008c66317ba24d6ecd19e07ddb1ffd63a68f2da2e8e0b` |
| `p15-overview-lift-1440.png` | `c535d22c2a2fe1d729eb15c75e3267eb1dfb6b4727e5efadb119bd4bc7f0a1a3` |
| `p15-overview-grasp-1440.png` | `be11c7d4429b2f86de774cd69416a71acadf1ce7a1328d8d3c8dd2b7b0ecdf4f` |
| `p15-transport-hold-1440.png` | `03046ca8500b130be669852554fa4a58610a9ffd3a92a212c70ad5146b4c0e25` |
| `p15-overview-hold-1440.png` | `575ea7f91ba1147d86771ab693b3bc94380fa079afa397c71c336e341da228e8` |
| `p15-evidence-1440.png` | `656367c1f274638757e3fc68641a57ba15c072bac0919700cbe2a752b4f2e848` |
| `p15-evidence-geometry-1440.png` | `e6e1ca1c7dd212762dd2e0f4e633ee7f9a6a945f5b3240b54e43d8b3590524e6` |
| `p15-evidence-20trials-1440.png` | `3cd819110a5211778ecb6aadca024d79c26bd6582616aeec881b219c9b8643e4` |
| `p15-evidence-faults-1440.png` | `98879ac366f71d36897d12e2e5b66f0d13fe5bbdba549f0221fc792467585255` |
| `p15-evidence-p01-fail-1440.png` | `4cdaa20cc3fc856657ba26df437e9e6a2dd1a591580ff079d8f1b47ddaf85500` |
| `p15-overview-1280.png` | `16374557acfe81abfbed06ce34608c49f4c151cc8b49c53458d40d8ebac636a0` |
| `p15-hold-1280.png` | `0efa1b4a2d4f7080d8bf6859d40f7e453fa3fc098bdbe61c2ef0437ccfd5f059` |
| `p15-evidence-1280.png` | `92194fdbc1a011b8c5980189c15c2337ee9dae8dbcc836786515594091d2a366` |
| `p15-about-1440.png` | `55627fed39d619572fc6c5b9b0b892e149c01e24ac5b5ddafbbf16d850b44907` |

---

## P2 · Single-Gear Insertion (addendum 2026-12-25 20:29)

Captured from the frozen `0.3.0-p2` UI build (`web/dist/index.html` SHA-256 `d86527799880c562729f1bb904ab0dfb9417f3238788652c4c5cce4083e3465f`) on hardware GPU (ANGLE/D3D11), 1440×900 unless noted. All poses come from recorded MuJoCo run `p2-20261225-201808`; P1.5/P0/P1 media and hashes above are unchanged.

| File | Content |
|---|---|
| `p2-above-shaft-1440.png` | Gear flat above shaft A; stage still parked at x=42.1 mm (t=7.90 s, Stage & Shaft camera) |
| `p2-demo.mp4` | P2 demo video: intro card → grasp/pin retract → flat lift → transport → stage deploy → insertion → release → P2 evidence → outro; ≈47.8 s, 1440×900, 15 fps capture of 60 Hz recorded states. **Single-gear P2 only; not a full V1.1 assembly video.** |
| `p2-evidence-1440.png` | P2 Evidence PASS tab — scope banner, highlight strip, checks (scroll 0) |
| `p2-evidence-faults-1440.png` | P2 Evidence — fault handling detail (scroll max 2102) |
| `p2-evidence-formal-1440.png` | P2 Evidence — clearances, 20/20 formal table, 5/5 faults (scroll 1500) |
| `p2-evidence-front-1440.png` | P2 Evidence — 10 checks + geometry/alignment table (scroll 700) |
| `p2-final-1440.png` | Final: hand clear, gear seated (offA 0.07 mm, axis tilt 0.00°, 120 seat contacts; t=13.3 s) |
| `p2-final-overview-1440.png` | Workcell overview of the released/seated state |
| `p2-flat-lift-1440.png` | Flat hand-only free lift (t=6.15 s, hand camera; lift ≈11.2 mm, axis near vertical) |
| `p2-grasp-pin-extended-1440.png` | Grasp verified, pin extended, stage parked (t=3.72 s, hand camera) |
| `p2-insertion-1280.png` | 1280×720 responsive check at insertion (t=9.74 s) |
| `p2-insertion-1440.png` | Hand lowering gear onto tapered shaft (t=9.74 s; insertion depth 8.31 mm; offA 0.23 mm; tilt 1.20°) |
| `p2-poster.jpg` | P2 poster: gear seated and released (hand clear) — from final still |
| `p2-release-1440.png` | Fingers releasing; gear seating on fixed seat (t=12.3 s, hand camera) |
| `p2-stage-deployed-1440.png` | Stage deployed 30 mm under the held gear; 0 gear contacts (t=8.62 s, Stage & Shaft camera) |

### P2 media checksums

| File | SHA-256 |
|---|---|
| `p2-above-shaft-1440.png` | 91ed7c6f2882ad0f862a15a5a3138b5d94e20d0bbcbb2b27be1d3be4552f3f7d |
| `p2-demo.mp4` | 42107461d5e93254b20fd63b6ba763410a92891154efd49d76094b1714dd0661 |
| `p2-evidence-1440.png` | e08c135d35b8a735406f005187f3122788244c552cee2e2faa93d68af7ccce58 |
| `p2-evidence-faults-1440.png` | 82d3c1260f0a3068c7b13d81c37a8e5c811374861a8a16ca7e6265dd05722b69 |
| `p2-evidence-formal-1440.png` | b60c029446f079314f5aef7355609f464c096a3cec23bbacbd96a832a94cb53e |
| `p2-evidence-front-1440.png` | b5ac3c165c68ff897676232914cf1302f755853f668175d7f1a7f39c1b5b1cb7 |
| `p2-final-1440.png` | b0cbd96e74c466326383111c54ac661567df4ec599a76bc87fca0d6edd1fab73 |
| `p2-final-overview-1440.png` | 28c53e6f165b8ef17fdeb033e057f368faaa0d87766f4b7dfa898b909d8ab9bc |
| `p2-flat-lift-1440.png` | 850cc8f7d244929b6e1899f5dbc154405dcb81957341d63e3fad029a81cbf952 |
| `p2-grasp-pin-extended-1440.png` | f839b3a6ead3c0198ab2bd9a950fd054aa70244fc926f9c79ae1165e57ec9a93 |
| `p2-insertion-1280.png` | 4a49e3fee5dab7d2464f7f2547ea58d49131b3f7b68e1966d8993dc1aeac60c1 |
| `p2-insertion-1440.png` | be5b7875a3ac5dcd4a0986af04f5141e889aa3f5ebe2ae9758b542ea60f50f87 |
| `p2-poster.jpg` | 87e56e627b29763129a08bb5d8c28d9aa90172ed3e094f0968ffbccbc856c1f6 |
| `p2-release-1440.png` | 2d0e07a9b3cc6fe8d53a6ac35927baf8204e9014edc42b727b27bc55a2d29b01 |
| `p2-stage-deployed-1440.png` | 778f3cd8033c1ca8db1316b7a8918fce04ee4fe5bc70ababe5d022210b1e8f63 |

## P3-ANIMATION (2026-12-25)

- `p3-animation-demo.mp4` — 79.0 s, 1440×900, 15 fps, H.264/yuv420p; **preset visual demonstration** captured from the live `/animation/` product. NOT a physics experiment. Intro/outro cards + 72.0 s animation. Full P2/P1.5 media above is unchanged.


## v1.1.0 Showcase (2026-12-25)

- `p3-animation-v1.1.0.mp4` — formal promo film: 1920×1080, 30 fps, H.264 High / yuv420p, 79.0 s; 3 s intro + 72.0 s cinema-mode body + 4 s outro; silent. SHA-256 `1f033532adb8c08dfd729c71d782ec6579bc33f4248b5b69794fe7d9ad29819a`. Optional subtitles: `p3-animation-v1.1.0-en.srt`, `p3-animation-v1.1.0-zh.srt`.
- `p3-animation-v1.1.0-poster.png` — 1920×1080 cinema final frame.
- `v1_1_0_hero.png`, `v1_1_0_grasp.png`, `v1_1_0_mesh.png`, `v1_1_0_transmission.png` — 1920×1080 product UI stills.
- `v1_1_0_promo_final.png`, `v1_1_0_promo_attitude.png`, `v1_1_0_promo_grasp.png`, `v1_1_0_promo_transmission.png` — 1920×1080 cinema stills.
- v1.0.0 film `p3-animation-demo.mp4` and all P2/P1.5 media above remain preserved unchanged.


## Public release promo assets (v1.1.0)

- `v1_1_0_banner.png` — GitHub project banner (1920×480).
- `v1_1_0_cover.png` — project cover / film intro frame (1920×1080).
- `v1_1_0_demo.gif` — 13 s animated preview (720 px, 12 fps): phase alignment → lower & mesh → transmission → final product.
- All artwork is original project work (CC BY 4.0); no third-party imagery/audio/fonts added. The body frames are captured from the live preset animation; the banner/cover use project-made gear motifs.

