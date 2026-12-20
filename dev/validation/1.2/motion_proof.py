"""Compare actual Godot MovieWriter output at one source frame per output frame."""
from pathlib import Path
from imageio_ffmpeg import get_ffmpeg_exe
import numpy as np,subprocess,os,re
work=Path(__file__).resolve().parent
root=work.parents[2]
preview=root/'previews'
ff=get_ffmpeg_exe()
rgb=[]
cmd=[]
parts=[]
def invoke(*args):
    return subprocess.run([ff,'-v','error','-nostdin','-y','-threads','4',*map(str,args)],cwd='C:/Windows/Fonts',check=True)
def title(txt,x,y,sz,col):
    return f"drawtext=fontfile=msyhbd.ttc:text='{txt}':fontcolor=0x{col}:x={x}:y={y}:fontsize={sz}"
def bar(x,y,w,h,col):
    return f'drawbox=x={x}:y={y}:w={w}:h={h}:t=fill:color=0x{col}'
def target(file,offset):
    roi=['-nostdin','-i',str(file),'-vf','crop=48:40:688:352','-vcodec','rawvideo','-pix_fmt','rgb24','-f','rawvideo','-']
    a=np.frombuffer(subprocess.check_output([ff,'-v','error','-threads','4',*roi]),np.uint8).reshape(-1,40,48,3).astype(float)
    r,g,b=a[offset:offset+210].transpose(3,0,1,2)
    y,x=np.meshgrid(np.arange(40),np.arange(48),indexing='ij')
    weights=np.clip(np.minimum(r,g)-b-39,0,115)*(y>8)*(y<27)*(abs(x-24)<=15)
    mid=(weights*x).sum((1,2))/weights.sum((1,2))
    assert np.isfinite(mid).all()
    rgb.append(f'{file.name} 210 frames. X change in pixels, median and p95: {np.percentile(abs(np.diff(mid)),[50,95])}')
for i,name in enumerate(['before','after']):
    for j,mode in enumerate(['walk','shoot']):
        file=work/f'flow_{name}_{mode}.avi'
        cmd.extend(['-threads','2','-i',str(file)])
        # The renderer can defer shutdown by a frame. Both runs begin
        # at frame 18. Select the same 210 frames of sustained movement.
        if mode=='walk':target(file,90)
        parts.append(f'[{i*2+j}:v]trim=start_frame=90:end_frame=300,settb=1/30,setpts=N,scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p[f{i}{j}]')
    parts.append(f'[f{i}0][f{i}1]concat=n=2:v=1:a=0,settb=1/30,setpts=N,split=2[main{i}][detail{i}]')
    parts.append(f'[main{i}]scale=896:504:flags=lanczos[w{i}]')
    parts.append(f'[detail{i}]crop=224:84:600:354,scale=896:336:flags=lanczos[d{i}]')
parts+=['color=c=0x09151d:s=1920x1080:r=30:d=14[base]','[base][w0]overlay=48:96[o1]','[o1][w1]overlay=976:96[o2]','[o2][d0]overlay=48:675[o3]','[o3][d1]overlay=976:675[proof]']
labels=[]
for x,t,c in [(48,'调整前','cfdbdf'),(976,'调整后','73ead0')]:
    labels.extend([bar(x,35,6,35,c),title(t,x+24,27,40,c),title('匀速行走',x+779,37,28,c)+":enable='lt(t,7)'",title('移动射击',x+779,37,28,c)+":enable='gte(t,7)'",title('固定区域放大   4×',x,619,25,'c9dadf'),bar(x+240,636,656,2,'26434e')])
    # Stationary ticks above and below the helmet, with no frame-dependent realignment.
    labels.extend([bar(x+462,675,3,30,c),bar(x+462,982,3,29,c)])
labels.extend([title('雾港撤离     /     移动流畅度对照',48,1030,23,'9ab2bd'),title('同一路线    ·    120 帧采样    ·    四分之一速度',str(1872)+'-text_w',1030,23,'b4cbce')])
parts+=['[proof]'+','.join(labels)+',format=yuv420p[out]']
staging=work/'proof.mp4'
invoke(*cmd,'-filter_complex_threads','4','-filter_complex',';'.join(parts),'-map','[out]','-an','-c:v','libx264','-crf','16','-preset','fast','-r','30','-frames:v','420','-threads','8','-movflags','+faststart','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',staging)
res=subprocess.run([ff,'-nostdin','-hide_banner','-nostats','-xerror','-i',str(staging),'-f','null','-'],stderr=subprocess.PIPE,check=True)
report=res.stderr.decode(errors='ignore')
assert int(re.findall(r'frame=\s*(\d+)',report)[-1])==420
invoke('-ss',2.4,'-i',staging,'-vf','scale=1000:-2','-frames:v','1','-q:v','2',work/'motion-proof.jpg')
os.replace(staging,preview/'移动与射击流畅度对比.mp4')
(work/'pixels.txt').write_text('\n'.join(rgb)+'\n420 frames @ 30 FPS, 14 seconds, silent.\n',encoding='utf8')
print(*rgb,sep='\n')
