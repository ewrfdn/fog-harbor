"""Summarize real-time runs in tmp/flow, e.g. python frame_report.py "*_walk" "*_shoot"."""
from pathlib import Path
import numpy as np,sys
base=Path(__file__).resolve().parent/'tmp'/'flow'
def run(name):
    f=base/(name+'.csv')
    if not f.exists():return
    a=np.genfromtxt(f,delimiter=',',names=True)
    t=a['time']; b=a[t>min(.8,t.max()*.3)]
    stamp=np.c_[b['px'],b['py']]
    dxy=np.linalg.norm(np.diff(stamp,axis=0),axis=1)
    dx,dt=np.diff(b['x']),b['dt'][1:]/1000
    active=b['simtime'][1:] if 'simtime' in b.dtype.names else b['time'][1:]
    move=(np.abs(np.abs(b['vx'][1:])-6.35)<.08)&(np.abs(b['vz'][1:])<.03)&(np.minimum(active%2.5,2.5-active%2.5)>.53)
    nav=b['ms'][1:][np.diff(b['nav'])>.1]
    ci=b['ms'][1:][np.diff(b['compilations'])>0]
    def num(v):
        return '/'.join([f'{x:.2f}' for x in np.percentile(v,[50,95,99,100])]) if len(v) else '-'
    print(f"{name} n={len(b)} fps={1000/np.mean(b['ms']):.1f} avg.ms {np.mean(b['ms']):.2f} 50/95/99/max {num(b['ms'])} gpu {num(b['gpu_ms'])} cpu {num(b['cpu_ms'])} >25ms {(b['ms']>25).sum()} >40ms {(b['ms']>40).sum()} nav {num(nav)} pipeline {num(ci)} coldpeak {a['ms'].max():.2f}")
    # Deliberately colliding with active zombies isn't free movement.
    if np.sum(move)>80 and np.max(b['live'])==0:
        m=dx[move]
        j=dxy[move]
        err=np.abs(np.abs(m)-6.35*dt[move])
        print(f"  steady n={len(m)} screen delta/step {num(j)} world stall {sum(abs(m)<.00025)} ({np.mean(abs(m)<.00025)*100:.2f}%) world err mm {num(err*1000)} camera dx {num(np.abs(np.diff(b['camx']))[move])}")
    if 'scene' in b.dtype.names:
        print("  hot phases P50/P95/P99/max /ms",*(k+" "+num(b[k]/1000.) for k in ['first_tick','physics_step','scene','render','after']),"focus/pauses",b['focus'].mean(),b['paused'].max())
    print('  slowest',', '.join(f"{b['time'][i]:.3f}s={b['ms'][i]:.1f}" for i in np.argsort(b['ms'])[-4:]))
if __name__=="__main__":
    for k in sys.argv[1:] or ['sample','*_walk']:
        for f in sorted(base.glob(k+'.csv')):run(f.stem)
