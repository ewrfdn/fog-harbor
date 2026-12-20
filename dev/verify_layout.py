"""Independent clearance / reachability checks against the Blender export."""
from pathlib import Path
import numpy as np,json,math,collections
data=json.loads((Path(__file__).parents[1]/'godot/assets/models/Layout.json').read_bytes())
def check_deck(deck):
    center=(128,211) if deck else (0,0)
    W,H=(28,24) if deck else (200,152)
    step=0.5
    xx=np.arange(-W,W,step)+center[0]
    yy=np.arange(-H,H,step)+center[1]
    clear=np.ones((len(yy),len(xx)),bool)
    walls=[]
    for i,(x,y,w,d,a,h) in enumerate(data['barriers']):
        if deck!=(y>170):continue
        walls.append((i,x,y,w,d,a))
        r=math.hypot(w,d)/2+1
        u,v=np.searchsorted(xx,[x-r,x+r])
        l,b=np.searchsorted(yy,[y-r,y+r])
        X,Y=xx[u:v][None,:]-x,yy[l:b][:,None]-y
        c,s=math.cos(a),math.sin(a)
        clear[l:b,u:v] &= (np.abs(c*X-s*Y)>w*.5+.52)|(np.abs(s*X+c*Y)>d*.5+.52)
    def cell(x,y):
        return (round((x-xx[0])/step),round((y-yy[0])/step))
    q=collections.deque([cell(*center)])
    accessible=np.zeros_like(clear)
    while q:
        u,v=q.popleft()
        if not 0<=v<len(yy) or not 0<=u<len(xx) or not clear[v,u] or accessible[v,u]:continue
        accessible[v,u]=True
        q.extend([(u-1,v),(u+1,v),(u,v-1),(u,v+1)])
    print('Quay' if deck else 'City','reachable floor',round(accessible.sum()*step**2),'m2 of',round(clear.sum()*step**2),'m2')
    ok=True
    for kind in ['gears','supplies','exits']:
        for item in data[kind]:
            x,y=item[-2:]
            if deck!=(y>170):continue
            u,v=cell(x,y)
            if accessible[v,u]:continue
            near=[]
            for i,px,py,w,d,a in walls:
                X,Y=x-px,y-py
                c,s=math.cos(a),math.sin(a)
                if abs(c*X-s*Y)<w*.5+1 and abs(s*X+c*Y)<d*.5+1:near.append((i,px,py,w,d))
            print('Issue',kind,item,near)
            ok=False
    return ok
if __name__=='__main__':
    assert all([check_deck(False),check_deck(True)])

