"""Build the three portable releases. No loose files outside the selected inputs are included."""
from __future__ import annotations

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import argparse, hashlib, json, re, shutil, sys

ROOT=Path(__file__).resolve().parents[1]
DIST=ROOT/'releases'
DIST.mkdir(exist_ok=True)
NAMES={'win':'雾港撤离-Windows.zip','site':'网页部署包.zip','source':'雾港撤离-源工程.zip'}
GAME=ROOT/'godot'
SITE=ROOT/'web'
WIN=ROOT/'windows'
SOURCE_SCRIPTS={'audio_desk','bullet_3d','field_ui','foundry','main_3d','player_3d','ruins_map_3d','upgrade_data','vfx_3d','xp_orb_3d','zombie_3d','firelight','colossus','prologue','airlift','street_cache','display_modes','barrel_blast'}
SKIP={'.godot','__pycache__','node_modules','.git','.vs','tmp','demo','addons','wet'}

def walk(path):
    for item in sorted(path.rglob('*')):
        if (item.is_file() and not item.is_symlink() and not set(item.relative_to(path).parts)&SKIP
            and not item.name.endswith(('.blend1','.pyc','.tmp','.bak'))):
            yield item

def site_files():
    for key in ('index.html','style.css','main.js','game.webmanifest','service-worker.js'):
        yield SITE/key
    for name in ('assets','licenses'):
        yield from walk(SITE/name)

def verify_site():
    app=(SITE/'main.js').read_text(encoding='utf-8')
    assert '__harborQA' not in app
    assert all(key in app for key in ('WebGPU','WebGL 2','雾港','Cinder','tactical/'))
    sw=(SITE/'service-worker.js').read_text(encoding='utf-8')
    manifest=json.loads(re.search(r'^const files=(\[.*?\])$',sw,re.M)[1])
    files={x.relative_to(SITE).as_posix() for x in site_files()}
    assert set(manifest)=={x for x in files if x!='service-worker.js' and not x.startswith('licenses/')}
    assert len(manifest)==len(set(manifest))
    assert not any('probe' in x for x in files)
    assert (SITE/'assets/layout.json').read_bytes()==(GAME/'assets/models/Layout.json').read_bytes()
    assert len(json.loads((SITE/'assets/pbr/index.json').read_bytes()))==26
    cues=json.loads((GAME/'assets/voice.json').read_text(encoding='utf-8'))['lines']
    bank=SITE/'assets/audio'
    assert {p.stem for p in bank.glob('vo_*.wav')}=={'vo_'+name for name in cues}
    assert len(list(bank.glob('*')))==40+len(cues)
    assert all((bank/(s+'.mp3')).is_file() for s in ('arrival','departure','fallout'))
    assert not any(s.lower().endswith(('.mp4','.webm','.ogv')) or s.startswith('assets/films/') for s in files)
    assert '<video' not in (SITE/'index.html').read_text(encoding='utf8').lower()
    assert (SITE/'assets/storm.bin').stat().st_size==64**3
    meta=json.loads((SITE/'assets/geometry.json').read_bytes())
    assert {'Lift','LiftTail','LiftRotor','LiftSlide','OpenWater','Incoming','Envelope','Prelude_RainMirror','Prelude_Slat29','Prelude_Kite','Ranger'} <= {n['name'] for n in meta['cast']['nodes']}

def sources():
    for key in ('project.godot','export_presets.cfg','icon.svg','icon.svg.import','.gitignore','.gitattributes','.editorconfig'):
        yield GAME/key
    for key in ['assets','scenes','shaders']:
        yield from walk(GAME/key)
    for file in walk(GAME/'scripts'):
        if file.name.split('.')[0] in SOURCE_SCRIPTS:yield file
    for p in [ROOT/'art',ROOT/'dev'/'tools',ROOT/'dev'/'replay-assets',ROOT/'web-src']:
        yield from walk(p)
    for p in sorted((ROOT/'dev').iterdir()):
        if p.is_file() and p.name!='验收记录.md' and p.suffix in ('.gd','.py','.md','.html','.ps1','.txt'):
            yield p
    for p in [ROOT/'手机扫码试玩.cmd',ROOT/'打开Godot工程.cmd',ROOT/'源工程说明.md']:
        yield p
    yield WIN/'游玩说明.txt'
    yield from walk(WIN/'Licenses')
    yield from site_files()

def assembly(target):
    assert target in NAMES
    out=DIST/NAMES[target]
    source=WIN if target=='win' else SITE if target=='site' else ROOT
    if target!='win':verify_site()
    if target=='win':
        files=[WIN/'FogHarbor.exe',WIN/'FogHarbor.pck',WIN/'游玩说明.txt',*walk(WIN/'Licenses')]
    elif target=='site':
        files=list(site_files())
    else:
        files=list(sources())
    assert len(files)==len(set(files))
    for file in files:
        assert file.is_file() and file.resolve().is_relative_to(source.resolve()),file
    tmp=out.with_suffix('.zip.building')
    print('Creating',out.name,'files',len(files),flush=True)
    with ZipFile(tmp,'w',compression=ZIP_DEFLATED,compresslevel=5,allowZip64=True) as z:
        for f in files:z.write(f,f.relative_to(source).as_posix())
    with ZipFile(tmp) as z:
        assert z.testzip() is None
        assert len(z.infolist())==len(files)
        if target=='win':assert all(f in z.namelist() for f in ('FogHarbor.exe','FogHarbor.pck','游玩说明.txt'))
        if target=='site':assert 'index.html' in z.namelist()
        if target=='source':
            assert 'godot/project.godot' in z.namelist()
            for stem in ('Harbour','Cast','Rescue','Prologue'):assert f'art/{stem}.blend' in z.namelist()
            for key in ['godot/shaders/dust_front.gdshaderinc','godot/assets/surfaces/WindSea.png','dev/replay-assets/old0.jpg','godot/shaders/street_rain.gdshader','godot/assets/surfaces/StormField.res','dev/display_test.gd','dev/frame_pacing.gd','web-src/src/display.ts','web-src/qa/display.mjs','dev/dust_test.gd','dev/film_test.gd','web-src/package-lock.json']:
                assert key in z.namelist(),key
            for name in SOURCE_SCRIPTS:assert f'godot/scripts/{name}.gd' in z.namelist()
            assert not any('/.godot/' in name or 'tmp/' in name for name in z.namelist())
    tmp.replace(out)
    print('Verified',out.name,out.stat().st_size,'bytes',flush=True)

def inventory():
    lines=[]
    for p in [*(DIST/v for v in NAMES.values()),ROOT/'雾港撤离-离线版.html',WIN/'FogHarbor.exe',WIN/'FogHarbor.pck',ROOT/'previews'/'雾港撤离-一分钟试玩.mp4',ROOT/'previews'/'雾港撤离-自动试玩全程.mp4',ROOT/'previews'/'移动与射击流畅度对比.mp4',ROOT/'previews'/'油桶连爆.mp4',*sorted((ROOT/'previews'/'story').glob('*.mp4'))]:
        if p.is_file():
            with p.open('rb') as f:
                digest=hashlib.file_digest(f,'sha256').hexdigest()
            lines.append(f'{digest}  {p.relative_to(ROOT).as_posix()}')
    (DIST/'SHA256.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('targets',nargs='*',help='win site source or hashes')
    which=a.parse_args().targets or list(NAMES)
    for target in which:
        if target!='hashes':assembly(target)
    inventory()
