"""Traffic scars, broken kerbs and street drainage. Deterministic per intersection."""
from streets import s, block, xy, light, database, M, P, C, dark, trim, hazard, tar, inst
import random
from math import sin,cos,pi,tau
from contextlib import contextmanager

def splinter(t,x,y,z,a,b,c,shade,skin,rng):
    n=5
    angle=rng.uniform(0,tau)
    rim=[(a*cos(angle+tau*k/n)*rng.uniform(.66,1.19),b*sin(angle+tau*k/n)*rng.uniform(.71,1.26)) for k in range(n)]
    t.loft([[(x+u,y+v,z) for u,v in rim],[(x+u*.75,y+v*.87,z+c*rng.uniform(.62,1.23)) for u,v in rim]],shade,skin)
def scarp(t,rng,depth):
    # dark aggregate core with ragged, heaved lip and standing water
    n=29
    pts=[]
    for i in range(n):
        a=tau*i/n
        r=rng.uniform(.78,1.13)+.13*cos(a*3)
        pts.append((1.47*r*cos(a),.924*r*sin(a)))
    inner=[(x*.62,y*.62,.054) for x,y in pts]
    belt=[(x*.84,y*.85,.106+rng.uniform(-.036,.047)) for x,y in pts]
    outer=[(x,y,.014+rng.uniform(.0,.017)) for x,y in pts]
    for j in range(n):
        k=(j+1)%n
        a=rng.choice(['716d68','888484','574c49','595457'])
        t.poly([inner[j],belt[j],belt[k],inner[k]],a,'Debris')
        t.poly([belt[j],outer[j],outer[k],belt[k]],'9c9a99','AsphaltPatch')
        t.poly([inner[j],inner[k],(0,0,.04)],'1c2024' if depth else '49413b','Standing' if depth else 'Debris')
        if j%3!=1:
            x,y,_=outer[j]
            splinter(t,x,y,.006,rng.uniform(.066,.283),rng.uniform(.076,.204),rng.uniform(.025,.14),a,C,rng)
    for i in range(24):
        a=rng.uniform(0,tau)
        r=rng.uniform(1,1.85)
        splinter(t,1.44*r*cos(a),.91*r*sin(a),.004,.043,.073,.031,rng.choice(['817970','8e8072','605b58']),P,rng)
def crack(t,rng,length,width):
    ox,oy=0.,0.
    prevl,prevr=(0.,0.,.031),(0.,0.,.031)
    n=round(length/.31)
    direction=rng.uniform(-.4,.4)
    for k in range(n):
        x=ox+rng.uniform(.19,.47)
        y=oy+rng.uniform(-.177,.177)+direction*.24
        rad=width*rng.uniform(.6,1.2)*max(0.,sin(pi*(k+1)/n))**.6
        l,r=(x,y-rad,.034),(x,y+rad,.034)
        t.poly([prevl,l,r,prevr] if k else [prevl,l,r],rng.choice(['14161b','201e1d','121518']),'Scar')
        if k>0 and k<n-1:
            t.poly([(prevl[0],prevl[1]-.024,.028),(x,y-rad-.022,.029),l,prevl],'79716b','Scar')
        if k and k%5==0:
            a=rng.choice([-1,1])
            t.poly([(x-rad*.8,y,.036),(x+rad*.63,y,.036),(x+rng.uniform(-.47,.57),y+a*rng.uniform(.52,1.16),.036)],'16171b','Scar',True)
        ox,oy=x,y
        prevl,prevr=l,r
def stain_trail(t,rng):
    # staggered dual skid marks. Use relief as a secondary brush mask.
    angle=rng.uniform(-.083,.079)
    for side in [-1,1]:
        y=side*.731
        for step in range(24):
            x=(step-12)*.437
            if step<3 and rng.randrange(4)==0:continue
            width=rng.uniform(.099,.192)
            for a in [-.3,.3]:
                t.quad(x,y+angle*x*x*.54+a*width,.028,.45,width*.47,'17171c','RubberMark',-angle*x)
def grate(t):
    t.box(0,0,.028,1.14,.57,.043,'555654',M)
    t.box(0,0,.052,1.016,.475,.025,'10141a')
    for i in range(-5,6):
        t.box(i*.091,0,.068,.036,.489,.042,'555a59',M)
    t.box(0,0,.069,1.01,.033,.046,'655646',M)
def manhole_cover(t):
    t.cyl(0,0,.049,.576,.062,'474646',M,18)
    t.cyl(0,0,.086,.55,.016,'16181a',M,18)
    t.band(0,0,.098,.444,.034,'675e57',M)
    t.band(0,0,.099,.485,.022,'7c7872',M)
    for k in range(-3,4):
        t.quad(.108*k,.0,.101,.035,.59,'5c5750',M)
        t.quad(.0,.108*k,.102,.59,.032,'535352',M)
    for k in range(10):
        a=k*tau/10
        t.cyl(.524*cos(a),.524*sin(a),.101,.022,.017,'828078',M,6)
def edge_fragment(t,rng):
    for j in range(23):
        u,v=rng.uniform(-1.82,1.87),rng.uniform(-.58,.58)
        r=rng.uniform(.053,.174)
        splinter(t,u,v,.022,r,r*rng.uniform(.69,1.09),r*rng.uniform(.34,.91),rng.choice(['b4aea4','817361','978c82','524e4b']),'Debris',rng)
    for j in range(5):
        t.box(rng.uniform(-1,1),rng.uniform(-.35,.35),.185,.26,.136,.091,'974e38','Fracture',yaw=rng.uniform(-2,2),lean=rng.uniform(-.34,.34))

def breakage(row,col):
    rng=random.Random(200+row*10+col)
    rf=rng.uniform
    if (row+col)%3!=1:
        # Flush with the road surface except the broken edges; no hidden obstacles.
        tx,ty=(3.69,-1.71) if (row,col)==(2,3) else (rf(-3.5,3.5),rf(-3.67,3.67))
        inst("Scarp_%d"%rng.randrange(5),lambda t:scarp(t,rng,rng.randrange(4)!=0),tx,ty,0,rf(-pi,pi))
    for i in range(rng.randrange(2,5)):
        crack_at=(rf(-6,4),rf(-6,5))
        with s.frame(*crack_at,0,rf(-pi,pi)):
            crack(s,rng,rf(3.8,9.6),rf(.023,.051))
    if col<6:
        for sign in [1,-1]:
            with s.frame(31,5.74*sign):
                grate_at=rf(-17.8,16.2)
                with s.frame(grate_at,0):grate(s)
                inst("KerbDebris_%d"%rng.randrange(6),lambda t:edge_fragment(t,rng),-grate_at,.03,0,.01)
                with s.frame(rf(-22,9),-rf(1,3)*sign,.003,rf(-.36,.31)):crack(s,rng,rf(4,9),rf(.022,.051))
                # Construction repairs with parallel seams and square utility cuts.
                if rng.randrange(3)==1:
                    with s.frame(rf(-19,19),-sign*1.35,.037,rf(-.16,.18)):
                        s.quad(0,0,0,3.15,2.21,'252423','Scar')
                        s.quad(0,0,.003,3.051,2.136,'96847d','AsphaltPatch')
                        if sign>0:manhole_cover(s)
        inst("Scarp_%d"%rng.randrange(5),lambda t:scarp(t,rng,True),rf(20,45),rf(-3.52,3.54),0,rf(-pi,pi))
        if rng.randrange(3):
            with s.frame(rf(12,49),rf(-1.68,1.64),.002,rf(-.18,.18)):stain_trail(s,rng)
    if row<4:
        for sign in [-1,1]:
            with s.frame(sign*5.79,35,.0,pi/2):
                with s.frame(rf(-21,21),0):grate(s)
                inst("KerbDebris_%d"%rng.randrange(6),lambda t:edge_fragment(t,rng),rf(-20,21),.04,0,.01)
        inst("Scarp_%d"%rng.randrange(5),lambda t:scarp(t,rng,True),rf(-3.17,3.28),rf(15,50),0,rf(-pi,pi))
        with s.frame(rf(-3.16,3.16),rf(18,50),0,rf(-2.7,2.6)):
            crack(s,rng,rf(5,9.48),.044)
        if rng.randrange(4):
            with s.frame(rf(-1.85,1.85),rf(12,54),.004,rf(1.4,1.79)):stain_trail(s,rng)

