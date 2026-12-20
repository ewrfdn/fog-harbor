"""Gather selected frames from the two local builds for the interactive screening page."""
from pathlib import Path
from imageio_ffmpeg import get_ffmpeg_exe
import json,shutil,subprocess
from reel import take
root=Path(__file__).resolve().parents[1]
tmp=root/'dev'/'tmp'
art=root/'previews'
out=art/'archive'
out.mkdir(parents=True,exist_ok=True)
refs=root/'dev'/'replay-assets'
ff=get_ffmpeg_exe()
def frame(src,dst,t,op='null'):
    subprocess.run([ff,'-v','error','-nostdin','-y',*(['-ss',str(t)] if t>0 else []),'-i',str(src),'-frames:v','1','-vf',op,'-q:v','2',str(dst)],check=True)
    assert dst.is_file() and dst.stat().st_size>1000,dst
for i,k in enumerate(('rifle02','shotgun01','gatling05','rifle05')):
    for edition,t in [('old','legacy'),('new','final')]:
        src=tmp/(t+'-'+k+'.jpg')
        name=edition+str(i)+'.jpg'
        if src.is_file():frame(src,out/name,0,'crop=904:372:534:310')
        else:shutil.copyfile(refs/name,out/name)
shots=sorted((art/'story').glob('*.mp4'))
for j,t in enumerate([28.54,21.47,4.32]):
    frame(shots[j],out/f'reel{j}.jpg',t)
if (tmp/'drum0002.jpg').exists():frame(tmp/'drum0002.jpg',out/'reel3.jpg',0)
else:shutil.copyfile(refs/'reel3.jpg',out/'reel3.jpg')
cue=take()
frame(art/'雾港撤离-自动试玩全程.mp4',out/'reel4.jpg',cue.light+.52)
html=(root/'dev'/'review.html').read_text(encoding='utf8')
html=html.replace('/*CAMPAIGN*/','clips.push('+json.dumps(cue.feature(),ensure_ascii=False)+')')
if not (art/'烟墙与楼体同步.mp4').exists():html=html.replace("$('side').hidden=$('detail').hidden","$('side').hidden=true")
(art/'行动回放.html').write_text(html,encoding='utf8')
print('Playback page ready')
