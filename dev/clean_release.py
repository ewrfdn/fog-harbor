"""Check the Windows build and reconstruct the project in a disposable, isolated copy.

Use after distribute.py. All writes by the import, export and Blender readback
tools stay in the extracted project or this build's validation log directory.
Optional --web uses the local npm cache, --art needs Blender on PATH.
"""
from __future__ import annotations

import argparse, hashlib, os, re, shutil, subprocess, tempfile, zipfile
from pathlib import Path
from distribute import ROOT, DIST, NAMES
WORK=ROOT/'dev'/'tmp'
LOGS=WORK/'clean12'
LOGS.mkdir(parents=True,exist_ok=True)
no_window={}
if os.name=="nt":
    si=subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow=subprocess.SW_HIDE
    no_window={'startupinfo':si,'creationflags':subprocess.CREATE_NO_WINDOW}

def digest(file):
    with file.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def run(label,cmd,where,timeout=300,*,engine=True):
    print(label,flush=True)
    r=subprocess.run(list(map(str,cmd)),cwd=where,timeout=timeout,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,**no_window)
    log=r.stdout.decode('utf-8','replace').replace('\r\n','\n')
    (LOGS/(label+'.log')).write_text(log,encoding='utf-8')
    errors=re.findall(r'^.*(?:SCRIPT ERROR:|SHADER ERROR:|^ERROR:).*$',log,re.M)
    if r.returncode!=0 or engine and errors:
        raise RuntimeError((label,r.returncode,errors[:3],log[-780:]))
    return log

def unpack(target,where):
    where.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(DIST/NAMES[target]) as z:
        for e in z.infolist():
            assert (where/e.filename).resolve().is_relative_to(where.resolve())
        z.extractall(where)
        print(target,'extracted',len(z.infolist()),flush=True)

def desktop(work):
    live=work/'便携 测试'
    unpack('win',live)
    for name in ['FogHarbor.exe','FogHarbor.pck','游玩说明.txt']:
        assert digest(live/name)==digest(ROOT/'windows'/name),name
    log=LOGS/'native-launch.log'
    run('launch',[live/'FogHarbor.exe','--audio-driver','Dummy','--windowed','--resolution','1366x768','--disable-vsync','--log-file',log,'--quit-after','210'],live,100)
    lines=log.read_text(encoding='utf-8')
    assert 'Vulkan' in lines and 'ERROR:' not in lines,lines[:500]
    print(lines[:210],flush=True)
    return live/'FogHarbor.pck'

def source(work,reference,web=False,art=False):
    src=work/'源工程'
    unpack('source',src)
    game=src/'godot'
    records=src/'dev'
    (records/'tmp').mkdir(exist_ok=True)
    shader=game/'shaders'/'dust_front.gdshaderinc'
    assert shader.is_file() and 'dust_arrival' in shader.read_text(encoding='utf8')
    assert (game/'project.godot').read_bytes()==(ROOT/'godot'/'project.godot').read_bytes()
    assert (game/'scripts'/'display_modes.gd').is_file() and (game/'assets'/'surfaces'/'StormField.res').is_file()
    assert not (game/'.godot').exists()
    godot=next((records/'tools'/'godot').glob('Godot*_console.exe'))
    def cli(title,*opts):
        return run(title,[godot,'--headless',*opts],game)
    cli('empty-import','--editor','--import')
    assert '0 failures' in cli('regression','--fixed-fps','60','--script',records/'regression.gd')
    out=src/'windows'/'FogHarbor.exe'
    cli('rebuild','--export-release','Windows',out)
    assert out.stat().st_size>2**23
    # A short smoke run checks the documented relative path from a fresh
    # unpack. The two-second run only verifies instrumentation and output.
    probe=run('frame-probe',[godot,'--path','./godot','--windowed','--resolution','1440x810',
        '--audio-driver','Dummy','--quit-after','320','--fixed-fps','120','--script','../dev/frame_pacing.gd',
        '--','mode=walk','tag=clean_walk','samples=240'],src,100)
    trace=records/'tmp'/'flow'/'clean_walk.csv'
    assert 'screen play' in probe and len(trace.read_text(encoding='utf-8').splitlines())==241
    summaries=[]
    for which,pack in [('released',reference),('rebuilt',out.with_suffix('.pck'))]:
        raw=cli('meshes-'+which,'--main-pack',pack,'--script',records/'mesh_digest.gd')
        data=re.findall(r'^(?:Harbour|Cast|Rescue|Prologue|Objects) .+',raw,re.M)
        assert len(data)==5,data
        summaries.append(data)
    assert summaries[0]==summaries[1],summaries
    print('Four imported scenes match.','\n'.join(summaries[0]),flush=True)
    if art:
        editor=shutil.which('blender')
        assert editor,'Blender missing'
        folder=src/'art'
        for name in ['Harbour','Cast','Rescue','Prologue']:
            log=run('blender-'+name,[editor,'--background',folder/(name+'.blend'),'--python-exit-code','1','--python',folder/'publish.py','--','--check'],folder)
            assert 'Checked '+name in log
            print(*re.findall(r'^(?:Gameplay records|Checked).*',log,re.M),flush=True)
    if web:
        folder=src/'web-src'
        node=Path(shutil.which('node')).resolve()
        npm=node.parent/'node_modules'/'npm'/'bin'/'npm-cli.js'
        assert npm.is_file()
        run('npm-offline',[node,npm,'ci','--offline','--ignore-scripts','--no-audit','--no-fund'],folder,engine=False)
        for task in ['check','build']:
            run('npm-'+task,[node,npm,'run',task],folder,engine=False)
        run('decode',[node,'qa/geometry.mjs'],folder)
        run('embed',[node,'tools/standalone.mjs'],folder)
        name='雾港撤离-离线版.html'
        assert digest(src/name)==digest(ROOT/name)
        print('Standalone rebuild matches',digest(src/name),flush=True)
    print('Verified',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--art',action='store_true')
    p.add_argument('--web',action='store_true')
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir=WORK,prefix='release-') as tmp:
        work=Path(tmp).resolve()
        assert work.parent==WORK.resolve() and work.name.startswith('release-')
        source(work,desktop(work),web=args.web,art=args.art)

