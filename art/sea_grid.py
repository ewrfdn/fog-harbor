"""Nonuniform editable water grids. A shared edge sequence keeps swell phase
continuous across the far shot and the playable harbour. All dimensions metres."""
from math import ceil

def samples(seq):
    out=[seq[0][0]]
    for (start,_),(finish,step) in zip(seq,seq[1:]):
        n=ceil((finish-start)/step)
        out.extend([start+(finish-start)*i/n for i in range(1,n+1)])
    return out

def span(s,xs,zs,dx=0,dz=0,y=-.92):
    p=[(x-dx,z-dz,y) for z in zs for x in xs]
    w=len(xs)
    f=[(u,u+1,u+1+w,u+w) for j in range(len(zs)-1) for u in range(j*w,j*w+w-1)]
    s.add(p,f,'183244','Sea')

def core():
    return samples([(-303,0),(-152,3.7),(78,2.02),(93,1.),(164,.48),(185,.93),(303,2.64)])

def inlet(s):
    z=samples([(148.,0),(158.,.92),(180.,1.44),(242.,.48),(274.,1.25)])
    span(s,core(),z,128.,211.)

def offshore(s):
    # Keep the inlet's exact row at z=274. The reverse shot skims the
    # 274–340 m strip, then sees the shock front from above. Resolve short
    # crests here without subdividing the entire background to that scale.
    xs=core()
    z=samples([(274.,0),(340.,.43),(408.,.72),(490.,1.24),(615.,2.55),(750.,4.),(1030.,8.)])
    span(s,xs,z)
    spans=[(-905.,-303.),(303.,905.)]
    for x1,x2 in spans:
        span(s,samples([(x1,0),(x2,8.4)]),samples([(-153.,0),(235.,7.8),(625.,8.4),(1030.,14.)]))
