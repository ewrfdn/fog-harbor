"""Render the Chinese radio, on-deck dialogue and movie mixes from local MiMo takes."""
from pathlib import Path
import json, subprocess, wave
import imageio_ffmpeg as ff
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'art'/'voice'
DEST=ROOT/'godot'/'assets'/'audio'
RATE=24000
F=ff.get_ffmpeg_exe()
LINES=json.loads((SRC/'lines.json').read_text(encoding='utf8'))['lines']
SPEAKER={'command':'指挥部','pilot':'飞行员','p2':'飞行员','hero':'主角','h2':'主角'}
rng=np.random.default_rng(1407)
def n(t):return round(t*RATE)
def ffread(path,fx,channels=1):
    out=subprocess.check_output([F,'-nostdin','-v','error','-i',str(path),'-af',fx,'-ar',str(RATE),'-ac',str(channels),'-f','f32le','-'])
    return np.frombuffer(out,'<f4').reshape((-1,channels)).astype(float)
def strip(a):
    # Remove long synthesis tails but retain consonants and breaths.
    voiced=np.where(abs(a)>.006)[0]
    return a[max(0,voiced[0]-n(.09)):voiced[-1]+n(.15)]
def sound(name):
    role=SPEAKER[LINES[name][0]]
    radio=(role!='主角' and name not in ['shock','board','safe'])
    fx='highpass=f=150,lowpass=f=4800' if radio else 'highpass=f=87,lowpass=f=10300'
    if name in ['brief','deadline','strike','alarm']:fx+=',atempo=1.08'
    a=strip(ffread(SRC/(name+'.wav'),fx)[:,0])
    rms=np.sqrt(np.mean(a*a))
    a=.81*np.tanh(a*(.166 if radio else .162)/rms)
    if radio:
        t=np.arange(n(.083))/RATE
        squelch=rng.normal(0,.048,len(t))*np.exp(-t*32)
        a=np.r_[squelch+.037*np.sin(t*6140)*np.sin(np.pi*t/.083)**4,a+.0021*rng.normal(size=len(a)),squelch*.75]
    a[:100]*=np.linspace(0,1,100)
    a[-360:]*=np.linspace(1,0,360)
    return a
def place(track,t,a):
    start=n(t)
    assert start+len(a)<=len(track),(t,len(a)/RATE,len(track)/RATE)
    track[start:start+len(a)]+=a
def mechanical(a):
    # Starter, generator idle, lift motor, arrival bell and latch.
    t=np.arange(n(6.1))/RATE
    def smooth(t):return np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
    spin=smooth((t-.03)/.84)
    phase=2*np.pi*np.cumsum((26+spin*34)*(1+.018*np.sin(t*31)))/RATE
    motor=smooth((t-.75)/.9)*(1-smooth((t-4.19)/.85))
    drive=2*np.pi*np.cumsum(88+motor*115)/RATE
    roll=.049*np.sin(phase)+.025*np.sin(2*phase)+.012*np.sin(phase*4.01)
    roll+=motor*(.039*np.sin(drive)+.015*np.sin(3*drive))
    a[:len(t)]+=roll*smooth(t*9)*(1-smooth((t-4.7)/1.15))
    for beat in (.08,.23,.44,.73,4.95,5.12):
        tt=np.arange(n(.23))/RATE
        hit=(.18*np.sin(712*tt)+.095*np.sin(1872*tt)+.05*rng.normal(size=len(tt)))*np.exp(-tt*29)
        place(a,beat,hit)
    for beat,hz in [(5.08,984),(5.28,739)]:
        tt=np.arange(n(.8))/RATE
        place(a,beat,.101*np.exp(-tt*5)*np.sin(2*np.pi*hz*tt))
def mix(key,parts,length=0):
    movie=length>0
    track=np.zeros(n(length if movie else 18))
    env=np.zeros(len(track))
    cues=[]
    end=0
    for name,t,segments in parts:
        a=sound(name)
        assert t>=end-.001,(key,end,t)
        place(track,t,a)
        end=t+len(a)/RATE
        role,words=LINES[name]
        assert ''.join(x[1] for x in segments)==words if segments else True
        for i,(at,text) in enumerate(segments or [(0,words)]):
            limit=t+segments[i+1][0] if segments and i+1<len(segments) else end
            cues.append([round(t+at,3),round(limit,3),SPEAKER[role],text])
        if movie:
            u=np.arange(len(track))/RATE
            env=np.maximum(env,np.clip((u-t+.18)/.18,0,1)*np.clip((end+.34-u)/.34,0,1))
    if movie:
        score=ffread(SRC/(key+'.ogg'),'anull',2)
        bed=np.zeros((len(track),2))
        span=min(len(bed),len(score))
        bed[:span]=score[:span]
        y=bed*(1-env[:,None]*.69)+track[:,None]*1.08
        y*=min(1,.948/np.max(abs(y)))
        subprocess.run([F,'-v','error','-y','-f','f32le','-ar',str(RATE),'-ac','2','-i','-','-ar','48000','-c:a','libvorbis','-q:a','6',str(DEST/(key+'.ogg'))],input=y.astype('<f4').tobytes(),check=True)
    else:
        if key=='hold':mechanical(track)
        y=track[:n(end+.15)]
        with wave.open(str(DEST/('vo_'+key+'.wav')),'wb') as w:
            w.setparams((1,2,RATE,0,'NONE','not compressed'))
            w.writeframes((np.clip(y,-.97,.97)*32767).astype('<i2').tobytes())
    print(key,round(end,2))
    return cues
films={
 'arrival':mix('arrival',[
 ('alarm',.74,[(0,'雾港紧急通报！'),(1.73,'丧尸病毒已扩散至全城，雾港已经沦陷。'),(6.04,'所有陆路出口已封锁。')]),
 ('strike',9.28,[(0,'军方即将对雾港实施核打击。'),(2.71,'最后一架救援直升机撤出后，空域将全面封锁。')]),
 ('hail',17.47,[(0,'地面人员，听得到吗？'),(2.38,'这里是救援七一，最后一班直升机。')]),
 ('copy',25.29,[]),('where',28.23,[])],32.66),
 'departure':mix('departure',[('board',5.11,[]),('go',9.08,[]),('shock',18.53,[]),('safe',22.79,[])],26),
 'fallout':mix('fallout',[('lost',.15,[]),('abort',3.09,[])],10)}
lines={'start':mix('start',[
    ('brief',.15,[(0,'大楼停电了，楼梯也塌了。'),(2.83,'你得找齐六个关键零件，'),(5.08,'修好发电机，坐升降机上楼。')]),
    ('deadline',8.35,[(0,'十八分钟内赶到六码头闸机。'),(3.,'零件位置已经标在地图上了。')])]),
    'hold':mix('hold',[('power',.58,[]),('roof',5.85,[(0,'看到楼顶信号灯了！'),(1.87,'六分钟后到，守住停机坪！')])])}
for k in ['site'+str(i) for i in range(6)]+['guard','return','warning','wave3','wave5','wave6','final']:
    lines[k]=mix(k,[(k,.04,[])])
for group in (films,lines):
    for name,seq in group.items():
        for t,e,person,line in seq:assert e>t and len(line)<=22,(name,line)
(DEST.parent/'voice.json').write_text(json.dumps({'films':films,'lines':lines},ensure_ascii=False,indent=2),encoding='utf8')
