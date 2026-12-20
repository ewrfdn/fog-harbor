"""Create throwaway probes for the actual release binary. No change to the shipping game."""
import sys,subprocess,re,shutil
from pathlib import Path
from zipfile import ZipFile
base=Path(__file__).resolve().parent
root=base.parents[2]
logs=base/'exe_checks'
logs.mkdir(exist_ok=True)
godot=next((root/'dev/tools/godot').glob('*_console.exe'))
si=subprocess.STARTUPINFO()
si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
si.wShowWindow=subprocess.SW_HIDE
def build(name):
    slot=logs/name
    slot.mkdir(exist_ok=True)
    game=slot/'godot'
    if not (game/'project.godot').is_file():
        if name=='old':
            with ZipFile(root/'dev/versions/1.1/releases/雾港撤离-源工程.zip') as z:
                for info in z.infolist():
                    # v1.1 was archived before the English directory rename.
                    if not info.filename.startswith('新建游戏项目/'):continue
                    info.filename='godot/'+info.filename.split('/',1)[1]
                    assert (slot/info.filename).resolve().is_relative_to(game.resolve())
                    z.extract(info,slot)
        else:
            sys.path.insert(0,str(root/'dev'))
            from distribute import GAME,sources
            for f in sources():
                if not f.is_relative_to(GAME):continue
                target=game/f.relative_to(GAME)
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(f,target)
    project=game/'project.godot'
    assert 'run/main_scene="res://scenes/' in project.read_text(encoding='utf8')
    project.write_text(project.read_text(encoding='utf8').replace('run/main_scene="res://scenes/Main.tscn"','run/main_scene="res://scenes/Bench.tscn"'),encoding='utf8')
    export=game/'export_presets.cfg'
    prefix='../开发记录/工具/templates/' if name=='old' else '../dev/tools/templates/'
    export.write_text(export.read_text(encoding='utf8').replace(prefix,(root/'dev/tools/templates').as_posix()+'/'),encoding='utf8')
    src=(root/'dev/frame_pacing.gd').read_text(encoding='utf8')
    src=src.replace('extends SceneTree','extends Node\nvar root:Window')
    src=src.replace('func _initialize():','func _ready():\n\tprocess_mode=Node.PROCESS_MODE_ALWAYS\n\troot=get_tree().root')
    src=re.sub(r'(?<!\.)\b(current_scene|process_frame|physics_frame|is_physics_interpolation_enabled|quit)\b',r'get_tree().\1',src)
    src=src.replace('path=ProjectSettings.globalize_path(get_script().resource_path).get_base_dir()+"/tmp/flow/"','path="user://"')
    (game/'scripts/bench.gd').write_text(src,encoding='utf8')
    (game/'scenes/Bench.tscn').write_text('[gd_scene load_steps=2 format=3]\n\n[ext_resource type="Script" path="res://scripts/bench.gd" id="1_probe"]\n\n[node name="Bench" type="Node"]\nscript = ExtResource("1_probe")\n',encoding='utf8')
    for step,args in [('import',['--editor','--import']),('pack',['--export-pack','Windows',slot/'Bench.pck'])]:
        print(name,step,flush=True)
        r=subprocess.run([godot,'--headless','--log-file',str(slot/(step+'.log')),*args],cwd=game,startupinfo=si,creationflags=subprocess.CREATE_NO_WINDOW,timeout=160,capture_output=True)
        text=(r.stdout+r.stderr).decode('utf8','replace').replace('\r\n','\n')
        (slot/(step+'.txt')).write_text(text,encoding='utf8')
        faults=[s for s in text.splitlines() if 'ERROR:' in s or 'WARNING:' in s]
        if r.returncode or faults:raise RuntimeError((step,r.returncode,faults[:5],text[-280:]))
    print(name,'ready',(slot/'Bench.pck').stat().st_size,flush=True)
if __name__=='__main__':
    for label in sys.argv[1:] or ['new','old']:
        assert label in ('new','old')
        build(label)

