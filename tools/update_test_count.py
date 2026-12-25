from pathlib import Path
files=['README.md','README.zh-CN.md','docs/P2_REPORT.md','docs/V1_1_FINAL_ACCEPTANCE.md','docs/RELEASE_NOTES_v0.3.0-p2.md','tools/make_p2_cards.py']
for f in files:
 p=Path(f); s=p.read_text(encoding='utf-8'); orig=s
 s=s.replace('**64 tests**','**66 tests**').replace('**64 项测试**','**66 项测试**')
 s=s.replace('# 64 passed','# 66 passed').replace('# 64 项','# 66 项')
 s=s.replace('`tests/` — 64 total (21 gear + 20 hand + 6 simulation + 5 API + 7 P1.5 + 5 P2)','`tests/` — 66 total (21 gear + 20 hand + 6 simulation + 5 API + 7 P1.5 + 5 P2 + 2 P3 experimental)')
 s=s.replace('`tests/` 共 **64** 项（21 齿轮 + 20 手结构 + 6 仿真 + 5 API + 7 P1.5 + 5 P2）','`tests/` 共 **66** 项（21 齿轮 + 20 手结构 + 6 仿真 + 5 API + 7 P1.5 + 5 P2 + 2 P3 实验）')
 s=s.replace('├─ tests/         64 automated tests','├─ tests/         66 automated tests').replace('├─ tests/         64 项自动测试','├─ tests/         66 项自动测试')
 s=s.replace('**64 passed**','**66 passed**').replace('64 tests, old runs/media preserved','66 tests, old runs/media preserved')
 s=s.replace('**64 passed** (21 gear + 20 hand + 6 simulation + 5 API + 7 P1.5 + 5 P2)','**66 passed** (21 gear + 20 hand + 6 simulation + 5 API + 7 P1.5 + 5 P2 + 2 P3 experimental)')
 s=s.replace('**64/64 pass** (adds 5 P2 tests + API updates)','**66/66 pass** (adds 5 P2 tests + 2 P3 experimental guards + API updates)')
 s=s.replace('# 64 tests','# 66 tests')
 s=s.replace('64 passed (after setup)','66 passed (after setup)')
 s=s.replace('· 64 tests','· 66 tests').replace('64 项','66 项')
 if s!=orig:
  p.write_text(s,encoding='utf-8'); print('updated',f)
