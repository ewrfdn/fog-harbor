"""Place shootable fuel drums and sealed aid/weapon cases in open sight lines.
Items are authored as Blender guides separate from permanent collision obstacles.
"""
from math import cos, sin, hypot, tau
from random import Random

def install(data):
    out=[]
    rng=Random(80810)
    keep=[p[-2:] for k in ('gears','supplies','exits') for p in data[k]]
    keep+= [data["start"],data["defence"]]
    solid=[(x,z,w*.5,d*.5,cos(a),sin(a)) for x,z,w,d,a,h in data["barriers"]]
    def clear(x,z,spacing,margin):
        if any(hypot(x-a,z-b)<2.7 for a,b in keep):return False
        if any(hypot(x-a,z-b)<spacing for _,a,b,_ in out):return False
        for a,b,w,d,c,s in solid:
            if abs(x-a)>w+d+margin or abs(z-b)>d+w+margin:continue
            if abs((x-a)*c-(z-b)*s)<w+margin and abs((z-b)*c+(x-a)*s)<d+margin:return False
        return True
    def put(kind,x,z,spacing=6.,margin=1.37,seek=3.):
        for i in range(61):
            a=i*2.39
            dist=seek*(i/60.)**.61
            xx,zz=round(x+dist*cos(a),2),round(z+dist*sin(a),2)
            if abs(xx)>197 or zz< -148.5 or (149.5<zz<188.):continue
            if not clear(xx,zz,spacing,margin):continue
            out.append([kind,xx,zz,round(rng.uniform(-.77,.76),4)])
            return True
    put(0,33.65,-4.22)
    put(0,31.25,-3.21,1.68)
    put(2,45.69,-6.61)
    for j,(x,z) in enumerate([(113,202),(143,220),(135,195),(121,227),(107,215),(149,207),(120,203),(136,219)]):
        put(0,x,z,4.8)
        if j==0 or j==1:put(0,x+2.35,z+.8,1.74)
    for i,(x,z) in enumerate([(122,217),(134,205),(148,224),(108,199)]):
        put([1,2,1,3][i],x,z,4.)
    # Each street has an offset set of choke points and a small number of pairs.
    for i in range(-3,4):
        for j in range(-2,3):
            x,z=i*64,j*72
            a=1 if (i+j)%2 else -1
            b=1 if (i+2*j)%3 else -1
            if i==0 and j==0:continue
            if put(0,x-3.23*a,z+11.6*b,9.,1.41,5.) and (i+j)%3==0:
                _,xx,zz,_=out[-1]
                put(0,xx+.63,zz+2.39*b,1.94,1.22,1.34)
            if i<3:put(0,x+27.+rng.uniform(-8.,9.),z+3.89*a,13.,1.4,3.88)
            if j<2:put((abs(3*i+j)%3)+1,x+5.18*b,z+31.+rng.uniform(-6.,6.),9.,1.27,4.91)
    for i,(slot,x,z) in enumerate(data["gears"]):
        if i%2:continue
        q=i*1.7
        put(0,x+7.2*cos(q),z+7.2*sin(q),7.,1.23,5.9)
    data["props"]=out
    print("Fuel and caches:",sum(r[0]==0 for r in out),"drums and",sum(r[0]>0 for r in out),"cases")

if __name__=='__main__':
    import json
    from pathlib import Path
    d=json.loads((Path(__file__).parents[1]/'godot/assets/models/Layout.json').read_bytes())
    install(d)
    print(d["props"][:18])
