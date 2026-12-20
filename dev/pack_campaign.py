"""Transcode a completed, uninterrupted campaign MovieWriter capture. Trim teardown frames only."""
import subprocess, os, re, json, sys
from pathlib import Path
from imageio_ffmpeg import get_ffmpeg_exe
ROOT=Path(__file__).resolve().parents[1]
TMP=ROOT/'dev'/'tmp'
if len(sys.argv)>1:
    label=sys.argv[1]
    if not re.fullmatch(r'[A-Za-z0-9_-]+',label):raise ValueError('Expected local take name')
    TMP=TMP/label
FF=get_ffmpeg_exe()
video=TMP/'campaign.avi'
report=(TMP/'filmcampaign.out').read_text(encoding='utf8',errors='replace')
err=TMP/'filmcampaign.err'
assert not err.exists() or not err.read_text(encoding='utf8',errors='replace').strip(),err
assert 'END won' in report and 'down 3' in report and 'Done recording movie' in report
duration=float(re.search(r'CAMERA ([\d.]+) end  won',report)[1])
n=round(duration*30)
print('Full campaign',duration,n,'frames',flush=True)
dest=ROOT/'previews'/'雾港撤离-自动试玩全程.mp4'
dest.parent.mkdir(parents=True,exist_ok=True)
work=TMP/'full-real.mp4'
subprocess.run([FF,'-nostdin','-loglevel','warning','-y','-stats','-i',str(video),
    '-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p',
    '-af',f'afade=t=out:st={duration-.21}:d=0.19','-t',str(duration),'-r','30',
    '-preset','fast','-c:v','libx264','-threads','10','-pix_fmt','yuv420p','-crf','18',
    '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac',
    '-ac','2','-ar','48000','-b:a','192k','-movflags','+faststart',str(work)],check=True)
result=subprocess.run([FF,'-nostdin','-xerror','-hide_banner','-loglevel','info','-threads','6',
    '-i',str(work),'-af','volumedetect','-nostats','-f','null','-'],check=True,stderr=subprocess.PIPE)
report=result.stderr.decode('utf8','replace')
frames=int(re.findall(r'frame=\s*([0-9]+)',report)[-1])
peak=float(re.findall(r'max_volume: ([-.0-9]+) dB',report)[-1])
samples=int(re.findall(r'n_samples: (\d+)',report)[-1])//2
assert abs(frames-n)<=1 and abs(samples-duration*48000)<2400 and -45<peak<=.02 and '1440x810' in report
print('Verified',frames,'frames, peak',peak,'dB, length',samples/48000,'file',work.stat().st_size)
os.replace(work,dest)
