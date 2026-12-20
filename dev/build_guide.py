"""Fill the self-contained file:// guide with the actual mission anchors and engine screenshots."""
from pathlib import Path
import json, shutil, re, subprocess
from imageio_ffmpeg import get_ffmpeg_exe
here=Path(__file__).resolve().parent
root=here.parent
album=root/'previews'
out=album/'archive'
out.mkdir(exist_ok=True,parents=True)
layout=json.loads((root/'godot'/'assets'/'models'/'Layout.json').read_bytes())
source=(here/'guide.html').read_text(encoding='utf-8')
stills=sorted(set(re.findall(r"'(0[0-9][a-d]) ",source)))
# Alternate field cameras for the asphalt, blocked intersection, rooftops and oil yard.
selected={'00b':'d02','00c':'d04','08c':'08b','01a':'08c','02a':'d11','09a':'d07','06a':'d10'}
for id in stills:
    key=selected.get(id,id)
    if id=='07c':
        subprocess.run([get_ffmpeg_exe(),'-v','error','-ss','4.98','-i',str(album/'story'/'02-撤离与核爆.mp4'),'-frames:v','1','-q:v','2','-y',str(out/'07c.jpg')],check=True)
        continue
    shutil.copyfile(here/'tmp'/('plate-'+key+'.jpg'),out/(id+'.jpg'))
for tag,title in [('overhead','城区俯瞰'),('quayside','防波堤俯瞰')]:
    shutil.copyfile(here/'tmp'/(tag+'.jpg'),out/(title+'.jpg'))
payload=json.dumps({k:layout[k] for k in ['gears','supplies']},separators=(',',':'))
assert len(stills)==32 and source.count('__LAYOUT__')==1
(album/'雾港导览.html').write_text(source.replace('__LAYOUT__',payload),encoding='utf-8')
print(len(stills),'engine photos and',len(layout['gears']),'gear anchors')
