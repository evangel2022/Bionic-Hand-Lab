from pathlib import Path
import json, platform, sys
R=Path('reports/v1_1_0'); env=json.loads((R/'clean_install_env.json').read_text(encoding='utf-8')); ui=json.loads((R/'clean_install_playback.json').read_text(encoding='utf-8'))
doc={
 'schema':'bhl.v1_1_0.clean_install_test.v1',
 'date':'2026-12-25 (Asia/Shanghai)',
 'environment':{'os':platform.platform(),'os_version':platform.version(),'host_python':sys.version.split()[0],'consumer_venv_python':'3.14.4','browser':'Chrome 160 headless (Playwright-core, hardware GPU ANGLE/D3D11)','node_required':False,'node_modules_in_zip':env['node_modules_present'],'used_dev_workspace':False,'pip_index_for_install':'default PyPI attempted first; Tsinghua mirror (https://pypi.tuna.tsinghua.edu.cn/simple) used for successful install because default index was ~25 kB/s'},
 'extraction':env,
 'quickstart':{
   'command':'.\\scripts\\quickstart.ps1 (actual script from extracted consumer ZIP)',
   'first_attempt':'pip install from default PyPI: slow scipy 37.3 MB download (~25 kB/s); test harness stopped waiting after 6 min; partial .venv left behind.',
   'observed_edge_case':'Re-running quickstart with a partial .venv (python exists, deps incomplete) skipped pip and failed: ModuleNotFoundError: No module named fastapi. Recovery: remove temp .venv and rerun quickstart; documented for users.',
   'second_attempt':'Removed incomplete temp .venv; set PIP_INDEX_URL to Tsinghua mirror; reran quickstart: .venv created, all requirements installed, server started on 8765, browser launched automatically.',
   'server_started':True,
   'venv_created_in_clean_package':True,
   'browser_auto_open_attempted':True
 },
 'ui_checks':ui,
 'restart':{'stop_result':'server on 8765 stopped; port closed (health request failed)','quickstart_restart_health_ok':True,'animation_status_after_restart':200,'version_1_1_0_present':True,'note':'second start reuses installed .venv and starts in a few seconds'},
 'asset_checks':{'promo_film_bytes':45030190,'gear_z31_status':200,'legacy_four_modes':['meshing','dexterity','p15','p2'],'legacy_page':'loaded'},
 'result':'PASS (10/10 UI checks; full 72.7 s real-time playback; restart OK)',
 'limitations':['Windows 11 / Python 3.14 / Chrome only tested.','Default PyPI was slow in this environment; mirror env used. Broadband-dependent install time.','First install interrupted leaves a partial .venv; user must delete .venv and rerun quickstart (observed; original v1.1.0 ZIP preserved unchanged; not patched in archive).','Node.js was not invoked; package contains prebuilt UIs. Node remains optional for development only.'],
 'preserved_zip_sha256':'31717303470f10fa4eb82edb9668ded4b8ca4665e1d6b072546a02c8a6108697'
}
(R/'clean_install_test.json').write_text(json.dumps(doc,indent=1),encoding='utf-8'); print('written; ui checks',ui['passed'],'/',ui['total'])
