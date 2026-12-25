# v1.1.0 Promo Film — Script, Timing & Subtitles

**Film:** `docs/media/p3-animation-v1.1.0.mp4` · 1920×1080 · 30 fps · H.264 High / yuv420p · **79.0 s**  
**Audio:** none (silent film). No music, no voice-over, no third-party audio. Subtitles/script below are **optional and replaceable**; the film is designed to be understood without narration.

Timeline: **0.0–3.0 s** intro card · **3.0–75.0 s** 12-stage cinema film (table times below are film times; animation `t = film time − 3.0`) · **75.0–79.0 s** outro card.

| Film time | Stage | On-screen title | Narration (optional EN) | 旁白（可选中文） |
|---:|---|---|---|---|
| 0.0–3.0 | Intro | PRECISION IN MOTION | A fixed five-finger hand. A 31T gear. Forty-eight millimetres. A mechanically grounded, preset 3D assembly film. | 一只固定的五指手。一只 31T 齿轮。48 毫米。一部机械结构可信的预设 3D 装配影片。 |
| 3.0–7.0 | 01 Initialize | Workcell Initialize | Seventeen-tooth pinion seated on shaft A. Thirty-one-tooth gear staged on an elevated locating nest. The CRAFT hand waits at open home. | 17T 小齿轮已落座于 A 轴；31T 齿轮位于抬高的定位巢；CRAFT 手在初始位待命。 |
| 7.0–11.5 | 02 Approach | Hand Approach | The open hand turns toward the 31T nest. Fingers approach straight and open — deliberately clearing the seated 17T pinion. | 张开的手转向 31T 齿轮巢。手指保持伸直、张开接近，刻意避开已落座的 17T。 |
| 11.5–15.5 | 03 Grasp | Finger Closure | The five fingers close around the tooth rim. This is a settled static contact snapshot — staged, not a physics-validated grasp. | 五指围绕齿缘闭合。这是静态落定接触快照——预设动作，不是物理验证过的抓取。 |
| 15.5–19.5 | 04 Pin Retract | Locating Pin Retract | The locating pin withdraws twelve millimetres. Its travel rail and pointer make the release visible. | 定位销回缩 12 毫米，行程轨与指针让释放过程清晰可见。 |
| 19.5–25.0 | 05 Lift | Gear Lift | The 31T gear clears the nest and is drawn toward the assembly zone. | 31T 齿轮离开齿轮巢，被带向装配区。 |
| 25.0–31.5 | 06 Attitude | Attitude Adjust | A preset in-hand attitude move: tilt, roll and yaw — choreography, not a proven physical reorientation. | 预设手内姿态调整：倾斜、侧倾与偏航——这是编排动作，不是已证明的物理重定向。 |
| 31.5–37.5 | 07 Transport | Transport to B | The hand swings the gear above the assembly area. | 手部将齿轮摆运至装配区上方。 |
| 37.5–44.0 | 08 Phase Align | Phase Alignment | Above shaft B, the 31T gear turns to the exact mesh phase: one hundred seventy-four point one nine degrees. | 在 B 轴上方，31T 齿轮转到精确啮合相位：174.19°。 |
| 44.0–51.0 | 09 Lower & Mesh | Lower & Mesh | The hand lowers the gear. Teeth meet at forty-eight millimetres; insertion reaches eight point five millimetres. | 手部下放齿轮。齿面在 48.000 mm 处啮合；插入深度达到 8.50 mm。 |
| 51.0–57.5 | 10 Release | Release & Withdraw | Fingers open and the hand withdraws. Both gears remain seated and meshed. | 手指张开、手部撤离；两只齿轮保持落座与啮合。 |
| 57.5–67.5 | 11 Transmission | Transmission Demo | The 17T drive turns one hundred eighty degrees; the 31T responds by minus ninety-eight point seven one degrees. The ratio is exactly minus seventeen over thirty-one. This is a kinematic display, not a measured hand-driven test. | 17T 主动轮旋转 180°；31T 响应 −98.71°。传动比精确为 −17/31。这是运动学展示，不是手驱动实测。 |
| 67.5–75.0 | 12 Final | Final Product | Seventeen and thirty-one teeth. Forty-eight millimetres. An assembly story told honestly. | 17 齿与 31 齿。48 毫米。一个被诚实讲述的装配故事。 |
| 75.0–79.0 | Outro | DESIGNED TO BE SEEN. HONEST BY DESIGN. | Real assets. Real geometry. Preset motion — disclosed, not disguised. Real physics status unchanged: P1.5 PASS, P2 PASS, P3-R4 BLOCKED. | 真实资产。真实几何。预设运动——明确披露，不伪装。真实物理状态不变：P1.5 PASS、P2 PASS、P3-R4 BLOCKED。 |

## Replaceable subtitle files

- English: `docs/media/p3-animation-v1.1.0-en.srt`
- 中文：`docs/media/p3-animation-v1.1.0-zh.srt`

Both SRT files use film time (including the 3 s intro and 4 s outro). Burn-in / mux example:

```powershell
# burn subtitles (requires ffmpeg with libass)
ffmpeg -i docs/media/p3-animation-v1.1.0.mp4 -vf "subtitles=docs/media/p3-animation-v1.1.0-en.srt" -c:v libx264 -crf 18 -c:a copy docs/media/p3-animation-v1.1.0-en-subbed.mp4
```

## Production notes

- Body frames: 2,160 deterministic captures at 30 fps from `/animation/?promo=1&paused=1&t=0&lang=en` with hardware GPU (ANGLE/D3D11, RTX 5050), 1920×1080; no dropped/duplicated frames; 0 console errors.
- Cards: project-generated 1920×1080 artwork (PIL, system fonts rendered only; no font files redistributed).
- Encode: H.264 High, yuv420p (tv), CRF 18, 30 fps, fast-start; 79.0 s.
- No music/voice; no third-party audio or footage. All 3D imagery is captured live from the product; no artificial “success” footage.
