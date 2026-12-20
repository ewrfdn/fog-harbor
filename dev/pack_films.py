"""Mix and encode the three engine shots into H.264/AAC for browser and local review.
Only the developer's own MovieWriter files and synthesized game stems enter the mix.
"""
from pathlib import Path
import json,re,subprocess,sys,os
import imageio_ffmpeg
ROOT=Path(__file__).resolve().parents[1]
TMP=ROOT/'dev'/'tmp'
SCORE=ROOT/'godot'/'assets'/'audio'
WEB=ROOT/'web'/'assets'/'films'
PROOF=ROOT/'previews'/'story'
FF=imageio_ffmpeg.get_ffmpeg_exe()
SHOTS={'arrival':('01-卷帘门与开场',32.66),'departure':('02-撤离与核爆',26.),'fallout':('03-收集超时',10.)}

def invoke(*argv):
    subprocess.run([FF,'-nostdin','-y','-v','error',*map(str,argv)],check=True)

def check(path,seconds,frames):
    result=subprocess.run([FF,'-hide_banner','-loglevel','info','-nostdin','-i',str(path),'-map','0:v:0','-f','null','-'],
                           stderr=subprocess.PIPE,check=True)
    report=result.stderr.decode('utf8','replace')
    assert not re.search('corrupt|Invalid data|conversion failed|decoding failed',report,re.I),report[-640:]
    count=int(re.findall(r'frame=\s*([0-9]+)',report)[-1])
    assert count>=int(seconds*frames)-1 and 'aac' in report,(path,count,seconds,report[:420])
    print(path.name,count,'frames',round(path.stat().st_size/1048576,2),'MiB',flush=True)

def encode(key,proof=False):
    title,length=SHOTS[key]
    raw=TMP/(key+'.avi')
    assert raw.is_file(),raw
    folder=PROOF if proof else WEB
    folder.mkdir(exist_ok=True,parents=True)
    out=folder/((title if proof else key)+'.mp4')
    tmp=TMP/(out.stem+'-staging.mp4')
    fps=60 if proof else 30
    size='1440:810' if proof else '1280:720'
    ins=['-i',str(raw),'-i',str(SCORE/(key+'.ogg'))]
    mix='[1:a]apad,atrim=0:'+str(length)+'[score]'
    if key=='arrival':
        ins+=['-i',str(SCORE/'rain.ogg'),'-i',str(SCORE/'port.ogg')]
        mix='[1:a]apad,atrim=0:32.66[opening];[2:a]atrim=0:3.9,afade=t=in:st=0:d=1.71,volume=0.175,adelay=28760:all=1[rain];[3:a]atrim=0:3.9,afade=t=in:st=0:d=2.06,volume=0.175,adelay=28760:all=1[street];[opening][rain][street]amix=inputs=3:normalize=0,afade=t=out:st=32.49:d=0.17[score]'
    n=round(length*fps)
    filt=f'[0:v]trim=end_frame={round(length*60)},setpts=PTS-STARTPTS,fps={fps},scale={size}:flags=lanczos:in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p[film]'
    invoke(*ins,'-filter_complex',filt+';'+mix,'-map','[film]','-map','[score]','-t',str(length),
           '-c:v','libx264','-profile:v','high','-crf','17' if proof else '22','-preset','fast' if proof else 'medium',
           '-g',fps*2,'-threads','6','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
           '-c:a','aac','-ar','48000','-ac','2','-b:a','192k' if proof else '144k','-movflags','+faststart',tmp)
    check(tmp,length,fps)
    os.replace(tmp,out)
    if key!='arrival' and not proof:
        # Hold the last composition beneath the end-of-run interface.
        jpg=folder/('aftermath.jpg' if key=='departure' else 'fallout.jpg')
        invoke('-ss',str(length-.061),'-i',out,'-frames:v','1','-q:v','2',jpg)

if __name__=='__main__':
    requested=[k for k in sys.argv[1:] if k in SHOTS] or list(SHOTS)
    for what in [False,True]:
        if not what and '--preview-only' in sys.argv:continue
        if what and '--site-only' in sys.argv:continue
        for k in requested:encode(k,what)
