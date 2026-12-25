"""Build the consumer-facing Bionic Hand Lab v1.1.0 release (allowlist; preserves all history)."""
from __future__ import annotations
import hashlib, json, os, shutil, stat, time, zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path('.').resolve()
REL = ROOT / 'release'
PKG = 'Bionic-Hand-Lab-v1.1.0'
PD = REL / PKG
ZIP = REL / (PKG + '.zip')
REP = ROOT / 'reports' / 'v1_1_0'

def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()

def copy_file(rel: str, dest_root: Path = PD):
    src = ROOT / rel
    if not src.is_file():
        raise FileNotFoundError(rel)
    dst = dest_root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)

def copy_tree(rel: str, dest_root: Path = PD, exclude=()):
    src = ROOT / rel
    for p in sorted(src.rglob('*')):
        if not p.is_file():
            continue
        r = p.relative_to(ROOT).as_posix()
        if any(x in r.split('/') for x in exclude) or '__pycache__' in r or p.suffix in ('.pyc', '.log', '.pid'):
            continue
        dst = dest_root / r
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)

def main():
    t0 = time.time()
    REL.mkdir(parents=True, exist_ok=True)
    if PD.exists():
        def err(f, p, e): os.chmod(p, stat.S_IWRITE); f(p)
        shutil.rmtree(PD, onexc=err)
    if ZIP.exists():
        ZIP.unlink()
    PD.mkdir(parents=True)

    # root essentials
    for f in ['README.md', 'README.zh-CN.md', 'LICENSE', 'NOTICE', 'VERSION', 'requirements.txt', 'requirements-video.txt']:
        copy_file(f)
    for f in ['quickstart.ps1', 'quickstart.bat', 'serve.ps1', 'setup.ps1']:
        copy_file(f'scripts/{f}')

    # prebuilt apps (viewer + showcase) and local server
    copy_tree('animation/dist')
    copy_file('animation/README.md')
    copy_tree('web/dist')
    copy_tree('simulation', exclude=('.git',))
    # real assets (with licences/provenance); exclude any nested .git/caches
    copy_tree('assets', exclude=('.git',))
    # legacy viewer data + small experiment metadata
    copy_tree('runs')
    copy_tree('experiments')
    # docs (markdown reports + media). Media includes v1.1.0 film, v1.0 archive film, P2/P1.5 media.
    for p in sorted((ROOT / 'docs').glob('*.md')):
        copy_file(p.relative_to(ROOT).as_posix())
    for f in ['docs/LICENSE']:
        if (ROOT / f).is_file(): copy_file(f)
    copy_tree('docs/media', exclude=('.git',))

    # curated screenshots
    shots = [
        'ui_01_initialize.png', 'ui_02_approach.png', 'ui_03_grasp.png', 'ui_04_pin_retract.png',
        'ui_05_lift.png', 'ui_06_attitude.png', 'ui_07_transport.png', 'ui_08_phase_align.png',
        'ui_09_lower_mesh.png', 'ui_10_release.png', 'ui_11_transmission.png', 'ui_12_final_product.png',
        'ui_13_about_en.png', 'promo_03_grasp.png', 'promo_06_attitude.png', 'promo_08_phase.png',
        'promo_09_lower_mesh.png', 'promo_11_transmission.png', 'promo_12_final.png',
    ]
    (PD / 'screenshots').mkdir(parents=True, exist_ok=True)
    for s in shots:
        shutil.copy2(ROOT / 'reports/v1_1_0/screenshots' / s, PD / 'screenshots' / s)
    # responsive screenshots from UI run
    for s in ['ui_1280x800.png', 'ui_1024x768.png', 'ui_768x900.png', 'ui_390x844.png']:
        src = ROOT / 'reports/v1_1_0/ui/screenshots' / s
        if src.exists():
            shutil.copy2(src, PD / 'screenshots' / s)
    # inside checksums
    files = sorted(p for p in PD.rglob('*') if p.is_file() and p.name != 'SHA256SUMS.txt')
    (PD / 'SHA256SUMS.txt').write_text('\n'.join(f'{sha(p)}  {p.relative_to(PD).as_posix()}' for p in files) + '\n', encoding='utf-8')
    # zip
    shutil.make_archive(str(REL / PKG), 'zip', root_dir=str(REL), base_dir=PKG)
    zh = sha(ZIP); zs = ZIP.stat().st_size
    (REL / f'{PKG}.SHA256SUMS.txt').write_text(f'{zh}  {PKG}.zip\n', encoding='utf-8')
    meta = {
        'package': PKG, 'version': '1.1.0', 'zip': str(ZIP.relative_to(ROOT)), 'zip_bytes': zs,
        'zip_mb': round(zs / 1048576, 2), 'zip_sha256': zh,
        'package_files_excl_sha': len(files), 'created_at': datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='seconds'),
        'consumer_allowlist': True, 'excluded': ['.venv', 'node_modules', 'caches', 'render frames', 'logs', '.git', 'tests/', 'reports/', '*.zip archives', 'raw research evidence'],
        'wall_seconds': round(time.time() - t0, 1),
    }
    (REP / 'release_manifest.json').write_text(json.dumps(meta, indent=1), encoding='utf-8')
    print(json.dumps(meta, indent=1))

if __name__ == '__main__':
    main()
