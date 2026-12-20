"""Turn the ground-level dock export into the roof of Port Authority 06.

From the project root run
  blender -b --factory-startup --python-exit-code 1 -P art/port_authority.py

Harbour.ground.glb is the untouched baseline. To incorporate other edits,
export the ground-level Harbour.blend and refresh that file first. Only the
new architecture is built in Blender. Its meshes are appended to the GLB
without re-exporting the city, water, ships or the game layout.
"""
from pathlib import Path
from math import pi, tau, sin, cos, ceil
import json
import random
import struct
import sys
import tempfile

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from studio import Sculpture, MODELS

SOURCE = HERE / 'Harbour.ground.glb'
TARGET = MODELS / 'Harbour.glb'
FLOOR = 32.0
CENTRE = (128, 211, 0)
LIFT = (128, 181.5, 0)
IRON, WALL = 'Steel', 'Stained'
LIGHT, SOFT = 'Glow', 'Weak'
OCHRE, ORANGE = 'e8a739', 'c25531'
MINT, ICE, RED = '4ee5ac', 'bde7f2', 'ff4128'
NIGHT, OXIDE, IVORY = '19272d', '4b5c60', 'ded5b8'
rand = random.Random(1967)


def guard(s, x, z, h, span, angle=0, lit=False):
    """Galvanised two-bar safety rail with steel toe board."""
    with s.frame(x, z, h, angle):
        s.box(0, 0, .095, span, .105, .19, '3a474c', IRON)
        for y, col in [(.55, OXIDE), (1.12, OCHRE)]:
            s.box(0, 0, y, span, .074, .077, col, IRON)
        n = ceil(span / 2.45)
        for i in range(n + 1):
            u = (i / n - .5) * span
            s.box(u, 0, .57, .082, .085, 1.14, OXIDE, IRON)
            if lit and i % 3 == 0:
                s.box(u, 0, 1.218, .112, .118, .132, ICE, SOFT)


def hazard(s, x, z, y, length):
    with s.frame(x, z, y):
        s.box(0, 0, 0, length, .082, .325, NIGHT, IRON)
        count = max(1, round(length / .45))
        for n in range(count):
            s.box(((n + .5) / count - .5) * length, 0, 0, .202, .089, .316,
                  OCHRE, 'Paint', roll=.49)


def marker(s, x, z, h):
    s.cyl(x, z, h+.22, .108, .44, OXIDE, IRON)
    for ht, rad, size, tint, coat in [
        (.39,.20,.13,NIGHT,IRON), (.50,.19,.074,IVORY,IRON),
        (.67,.158,.29,RED,'SirenRed'), (.835,.173,.056,'753523',IRON),
        (.879,.106,.044,RED,LIGHT)]:
        s.cyl(x, z, h+ht, rad, size, tint, coat, 12)


def condenser(s, x, z, h):
    """Roof-mounted twin fan plant, with slatted AC grille and access feet."""
    b = s.box
    with s.frame(x, z, h):
        for a in (-1, 1):
            b(1.14*a, 0, .12, .18, 1.87, .24, NIGHT, IRON)
        b(0, 0, .73, 3.17, 1.71, 1, '738482', IRON)
        b(0, 0, 1.23, 3.24, 1.79, .086, 'a1aba1', IRON)
        b(0, .868, .76, 2.92, .056, .84, NIGHT, IRON)
        for j in range(7):
            b(0, .912, .4+j*.112, 2.84, .11, .041, OXIDE, IRON, lean=.28)
        for a in (-1,1):
            with s.frame(.78*a, 0):
                s.cyl(0, 0, 1.3, .665, .076, NIGHT, IRON, 16)
                s.cyl(0, 0, 1.344, .158, .079, '89999a', IRON)
                for i in range(5):
                    with s.frame(0, 0, 0, i*tau/5):
                        b(.32, 0, 1.35, .55, .185, .021, '566266', IRON, yaw=.28)
                for i in (-3,-2,-1,0,1,2,3):
                    b(i*.157, 0, 1.392, .035, 1.32-.055*i*i, .031, 'b0bdb6', IRON)


def facade(s, half, depth):
    """Each facade looks along local +Z. Skip bays occupied by circulation cores."""
    b = s.box
    with s.frame(0, depth):
        b(0, .13, 5.03, half*2+.36, .72, .59, '7a8582', WALL)
        b(0, .24, 5.21, half*2+.64, .76, .107, OCHRE, IRON)
        b(0, .16, 29.09, half*2+.46, .86, .57, 'a9aba4', 'Cast')
        b(0, .29, 29.39, half*2+.76, .79, .184, ORANGE, IRON)
        b(0, .13, 30.05, half*2+.55, .53, 1.01, NIGHT, IRON)
        for level in range(7):
            y = 6.95+level*3.42
            b(0, .18, y+1.38, half*2+.45, .68, .18, '9ea6a0', 'Cast')
            b(0, .112, y-1.12, half*2+.33, .43, .122, '384b50', IRON)
        bays = round((half - 5.05) / 4)
        width = (half - 5.05) / bays
        for a in (-1, 1):
            for j in range(bays):
                x = a*(4.9 + (j+.5)*width)
                with s.frame(x, 0):
                    b(0,.056,2.4,width-.35,.13,4.13,'27373c',IRON)
                    b(0,.134,2.36,width-.62,.117,3.72,'8c9592','Shutter')
                    b(0,.23,4.34,width-.25,.57,.196,OXIDE,IRON)
                    b(0,.488,4.24,1.33,.082,.089,'ffc372' if j % 2 else '987755',SOFT)
                    b(0,.23,29.99,width-.29,.55,.61,'465557',IRON)
                    b(0,.53,30.03,width-.41,.068,.118,'dd9857' if j % 3 == 0 else '262e31',SOFT)
                    for level in range(7):
                        y = 6.95+level*3.42
                        p = width - .46
                        b(0,.063,y,p+.128,.172,2.33,'18252b',IRON)
                        lit = rand.random() < (.22 if level in (1,5) else .105)
                        shade = rand.choice(['c49158','e7b879','86c2cc','94b9bc'] if lit else
                                            ['233544','17232e','20323b','263942','18222c'])
                        b(0,.154,y,p,.071,2.088,shade,SOFT if lit else 'Glass')
                        b(0,.225,y+.53,p+.032,.083,.072,'35474e',IRON)
                        b(0,.218,y,.077,.108,2.12,'324044',IRON)
                        b(0,.219,y-1.072,p+.171,.382,.136,'838983','Cast')
                        if lit:
                            b(0,.201,y+.87,p-.14,.026,.254,'5e675e',IRON)
                            if rand.random() < .48:
                                b(p*.245,.217,y-.255,p*.463,.033,1.47,'424745',IRON)
                        elif rand.random() < .087:
                            b(.13,.406,y-.75,1.19,.53,.605,'839191',IRON)
                            for k in range(3):
                                b(.13,.684,y-.87+k*.136,1.02,.033,.079,NIGHT,IRON)
                    u = a * (width*.5-.12)
                    if j % 3 == 1:
                        b(u,.23,15.64,.409,.91,30.21,'a3aaa4',WALL)
                        b(u,.692,17.2,.215,.074,22.27,'63787c',IRON)
                        b(u,.734,27.2,.222,.041,2.04,ORANGE,IRON)
                    else:
                        b(u,.14,15.64,.218,.58,30.21,'87928f',WALL)
            u = (half-.57)*a
            b(u,.2,15.13,1.24,.74,31.67,'7f8a87',WALL)
            b(u,.62,17.19,.77,.17,23.11,'84432e','Corrode')
            for k in (-1,1):
                s.cyl(u+k*.229, .792, 15.28, .123, 30.62, '88908b', IRON, 8)
            for j in range(8):
                b(u,.79,1.57+j*3.85,.989,.442,.124,'36474d',IRON)
            for j in range(3):
                b(u,.78,1.68+j*.86,1.11,.47,.34,OCHRE if j != 1 else NIGHT,IRON)


def port():
    s = Sculpture()
    b = s.box
    # A flared marine caisson and a double-height machinery floor, seven
    # control-room floors and the transfer beams directly below the pad.
    b(0,0,-1.5,55.53,47.54,3.21,'646963',WALL)
    b(0,0,.29,55.08,47.14,.48,'777c78','Cast')
    b(0,0,15.51,53.4,45.4,30.65,'99a6a2',WALL)
    b(0,0,30.62,55.65,47.65,.41,'777e7b','Cast')
    for i in range(4):
        with s.frame(0,0,0,i*pi*.5):
            half,depth = (22.7,26.7) if i % 2 else (26.7,22.7)
            facade(s, half, depth)
            for a in (-1,1):
                # Reinforced vertical service ribbons flank each stair core.
                x=4.53*a
                b(x,depth+.24,15.3,1.22,1.12,31,'939b93',WALL)
                b(x,depth+.803,17,.849,.155,23.8,'3d545b',IRON)
                for j in range(7):
                    b(x,depth+.898,6.94+3.42*j,.59,.067,1.81,'6e9fa1' if j%3==0 else NIGHT,SOFT)
                for j in range(5):
                    b(a*(6.6+j*(half-7.9)/4),depth+.86,.03,.79,.61,2.54,NIGHT,IRON)
    s.build('PortAuthority06', CENTRE)


def headhouse(s, x, front, width, length, title, bottom=-2):
    """A walk-in stair landing facing +Z. All posts are outside the playable bounds."""
    b = s.box
    w = width*.5
    with s.frame(x, front, FLOOR):
        b(0,-length*.5,(bottom-FLOOR-.53)*.5,width,length,FLOOR-bottom-.53,'8b9692',WALL)
        b(0,-length*.5,-.45,width+.22,length+.28,.317,'43545a',IRON)
        for a in (-1,1):
            b(a*(w-.3),-length*.5,1.53,.58,length,3.83,'899492',WALL)
            b(a*(w-.4),-.043,1.42,.651,.61,3.09,OXIDE,IRON)
            b(a*(w-.4),.28,1.35,.43,.035,1.49,ORANGE,IRON)
            b(a*(w-.4),.293,2.38,.23,.121,.19,RED,LIGHT)
            b(a*(w-.39),-.069,.32,.831,.97,.64,NIGHT,IRON)
            b(a*(w-.39),-.069,.449,.838,.987,.12,OCHRE,IRON)
        # Dark interior, ribbed top landing, bright emergency strip lights.
        b(0,-length+.08,1.56,width-.83,.34,3.74,'192126',IRON)
        b(0,-length*.49,3.42,width+.44,length+.68,.353,'7f8782',WALL)
        b(0,-length*.49,3.658,width+.56,length+.83,.133,OXIDE,IRON)
        b(0,.145,3.085,width+.16,.41,.77,NIGHT,IRON)
        s.text(title,0,.364,3.084,width*.694,.427,'dfdec7',SOFT)
        b(0,.313,2.696,width-.94,.107,.071,ICE,LIGHT)
        for j in range(7):
            b(0,-.59-j*.42,.048,width-1.11,.092,.067,'7f7968',IRON)
        for a in (-1,1):
            b((w-.674)*a,-1.38,1.06,.082,2.48,.124,OCHRE,IRON)
            b((w-.674)*a,-1.38,.601,.066,2.48,.071,OXIDE,IRON)
            b((w-.674)*a,-.177,.5,.078,.102,1.16,OXIDE,IRON)
            b((w-.625)*a,-1.56,2.21,.139,2.79,.101,'db8949',SOFT)
        # Exterior lift/stair core, intermittent horizontal slit windows.
        with s.frame(0,-length,0,pi):
            b(0,.026,-14.65,width-.64,.278,29.65 if bottom < 0 else 17.5,'455f67',IRON)
            for n in range(7):
                y=-25.04+3.42*n
                if y+FLOOR < bottom+.57:
                    continue
                b(0,.206,y,width-1.25,.135,1.29,NIGHT,IRON)
                b(0,.289,y,width-1.54,.071,.969,'dbaa68' if n%3==0 else '28404c',SOFT if n%3==0 else 'Glass')
                b(0,.325,y,.094,.088,1.117,OXIDE,IRON)
                b(0,.346,y-.614,width-1.05,.31,.169,'97a09c',WALL)
            b(0,.166,1.19,width-.1,.38,4.57,'48626a',IRON)
            b(0,.382,3.06,width-.1,.053,.39,ORANGE,IRON)
            s.text('06',0,.386,1.24,min(3.85,width-.71),2.662,IVORY,SOFT)
        for j in (-1,1):
            with s.frame(j*w,-length*.5,0,j*pi*.5):
                b(0,.086,-12.69,length-.67,.25,23.4,'6f7e7d',WALL)
                for n in range(7):
                    y=-25.04+3.42*n
                    if y+FLOOR > bottom+.57:
                        b(0,.24,y,length-.97,.093,.75,'222f36','Glass')
                for k in (-1,1):
                    b(k*(length*.5-.19),.14,(bottom-FLOOR+3.37)*.5,.317,.491,FLOOR+3.37-bottom,'949d93',WALL)
        condenser(s,0,-length*.56,3.736)
        for j in (-1,1):
            marker(s,j*(w-.18),-length+.17,3.736)


def circulation():
    s = Sculpture()
    b = s.box
    for i in (1,2,3):
        with s.frame(0,0,0,i*pi*.5):
            if i == 2:
                headhouse(s,0,-27.84,8.73,6.41,'STAIR   03')
                for a in (-1,1):
                    guard(s,a*4.27,-25.88,FLOOR,3.89,pi*.5,True)
                    b(a*3.86,-25.33,15.83,.586,5.35,31.70,'77817c',WALL)
                b(0,-25.33,15.27,7.72,5.35,32.62,'687678',WALL)
                b(0,-25.33,31.39,8.51,5.35,.86,'475a61',IRON)
            else:
                headhouse(s,0,-35.936,6.98,6.21,'STAIR   %02d'%(4 if i==1 else 2))
                # Cross galleries carry the existing crane frames, steel
                # equipment plinths and maintenance walkways on either flank.
                b(0,-34.61,30.39,35.1,4.72,.883,'7c8482',WALL)
                b(0,-34.61,30.925,34.93,4.96,.281,'354950',IRON)
                b(0,-31.57,31.16,6.81,9.21,1.02,'6d7d7b',WALL)
                b(0,-32.38,15.1,5.83,7.15,32.9,'465b60',IRON)
                for j in (-1,1):
                    guard(s,j*3.26,-31.91,FLOOR,7.84,pi*.5,True)
                    for d in (5.34,11.05,16.38):
                        u=j*d
                        b(u,-34.26,14.33,1.62,2.43,32.53,'87908d',WALL)
                        b(u,-34.26,.5,2.24,3.18,3.26,'565d5a','Cast')
                        b(u,-30.48,28.73,1.11,8.96,.94,OXIDE,IRON)
                        s.tube((u,-27,21.64),(u,-34.23,29),.402,'7e6452','Corrode',6)
                        s.tube((u,-34.23,21.64),(u,-27,29),.254,OXIDE,IRON,6)
                    for k in range(4):
                        b(j*10.93,-34.34,5.78+6.77*k,12.5,1.74,.65,'728083',WALL)
                    guard(s,j*10.41,-36.88,31.07,13.72,lit=True)
                    guard(s,j*17.29,-34.53,31.07,4.69,pi*.5)
    # A separate north stair serves the original spawn lane beside the cargo lift.
    headhouse(s,6.44,-25.9,4.09,5.58,'STAIR   01')
    b(6.44,-24.57,15.18,4.06,3.24,33.1,'768584',WALL)
    b(6.44,-24.97,31.813,4.08,2.12,.36,'8c9691',IRON)
    for a in (-1,1):
        for k in range(9):
            b(6.44+a*1.531,-25-k*.18,32.03,.13,.102,.049,OCHRE,'Paint')
    s.build('EmergencyStairs06',CENTRE)


def lift_shaft():
    s = Sculpture()
    b = s.box
    # The existing low-level Footbridge ends at Z 176.92. No part of the
    # shaft traverses the clear opening between the two running rails.
    b(0,-4.055,-.14,7.341,1.13,.336,'607277',IRON)
    b(0,0,-1.331,8.56,8.23,1.252,'667371',WALL)
    # The nearest face of each floor number clears the rear sill of the
    # car by 117 mm throughout its 32 m travel.
    with s.frame(0,.43):
        b(0,4.65,16.31,8.528,2.23,31.27,'45585e',IRON)
        b(0,4.66,.14,8.582,2.28,2.2,'6a7272',WALL)
        for j in range(9):
            y=1.22+3.52*j
            b(0,3.448,y,7.93,.241,.166,'202f34',IRON)
            b(0,3.441,y+.288,5.76,.24,.103,OCHRE,IRON)
            b(0,3.385,y+1.71,2.09,.205,2.33,'25363e',IRON)
            s.text('%02d'%(j+1),0,3.253,y+1.75,1.37,1.526,'afc8c7',SOFT,pi)
            for a in (-1,1):
                b(a*2.24,3.428,y+1.69,1.38,.216,2.16,'263339','Shutter')
                b(a*2.23,3.307,y+2.768,.984,.09,.066,'f3a757',LIGHT)
    for a in (-1,1):
        u=3.81*a
        guard(s,a*3.57,-4.75,0,2.41,pi*.5)
        # Slender open-front guide masts keep the moving car visible.
        for k in (-1,1):
            z=3.21*k
            b(u,z,17.09,.46,.41,36.44,'475965',IRON)
            b(u,z-.223,17.09,.271,.085,36.43,OCHRE,IRON)
            b(u,z,1.13,.819,.842,2.97,'838379',WALL)
            b(u,z,2.44,.853,.896,.21,OCHRE,IRON)
            b(u,z,35.17,.669,.683,.495,NIGHT,IRON)
            marker(s,u,z,35.429)
            b(a*3.42,z*.814,17.71,.137,.17,35.6,'c3c4b1',IRON)
            for n in range(10):
                y=2.01+3.45*n
                b(u,z,y,.631,.626,.225,'2c434b',IRON)
                b(u,z-.337,y+.253,.329,.139,.24,ICE if n%3==0 else 'ef732a',SOFT)
        b(u,0,35.056,.73,7.36,.734,'617078',IRON)
        b(u,0,34.643,.461,5.31,.127,ICE,LIGHT)
        for n in range(10):
            y=1.46+3.36*n
            b(u,0,y,.217,6.49,.15,OXIDE,IRON)
            if n in (0,3,6,9):
                s.tube((u,-3.2,y),(u,3.2,y+3.31),.088,'8e9691',IRON,6)
            b(a*3.494,0,y,.391,.864,.413,'2e4045',IRON)
        b(a*3.49,0,17.416,.211,.32,35.13,'9ba7a4',IRON)
        for dz in (-.37,.37):
            s.cyl(a*3.211,dz,17.34,.036,35.26,'535b5a',IRON,7)
        # Cable drums and suspension hardware anchored to the head frame.
        s.tube((a*3.12,0,35.086),(a*4.116,0,35.086),.511,ORANGE,IRON,14)
        for x in (3.15,3.51,4.08):
            s.tube((a*x,0,35.086),(a*(x+.119),0,35.086),.596,NIGHT,IRON,14)
        for k in range(5):
            b(a*3.82,-2.694+k*.271,35.46,.54,.099,.084,OCHRE,'Paint')
    # A high lintel only at the top, no girder cutting through the car path.
    b(0,-3.27,35.422,8.16,.505,.947,NIGHT,IRON)
    b(0,-3.36,35.896,8.55,.715,.129,OCHRE,IRON)
    b(0,-3.32,34.924,6.37,.285,.072,ICE,LIGHT)
    s.text('LIFT    06',0,-3.55,35.415,3.32,.522,IVORY,SOFT,pi)
    for a in (-1,1):
        hazard(s,a*2.795,-3.545,35.42,1.597)
    # Recess the upper threshold to clear the south lip of the platform.
    for a in (-1,1):
        b(a*4.035,4.551,32.58,.245,1.97,1.19,OXIDE,IRON)
        b(a*4.035,4.551,33.225,.293,2.07,.097,OCHRE,IRON)
        b(a*3.451,4.67,32.028,.198,2.188,.048,'68e8bf',SOFT)
    s.build('LiftTower06', LIFT)


def freight_lift():
    """Only this mesh moves. Floor is local Y=0 and both approaches are open."""
    s = Sculpture()
    b = s.box
    b(0,0,-.317,6.27,6.977,.478,'475051',IRON)
    b(0,0,-.092,6.13,6.919,.184,'96988f','Plate')
    b(0,0,-.021,4.58,5.51,.042,'687275',IRON)
    for k in (-1,1):
        hazard(s,0,k*3.47,-.277,6.35)
        b(0,k*3.479,-.513,6.343,.173,.082,'342c24',IRON)
        for a in (-1,1):
            b(a*2.619,k*3.529,-.256,.514,.055,.156,'ff7133',LIGHT)
            b(a*2.942,k*3.26,.686,.233,.233,1.511,NIGHT,IRON)
            b(a*2.942,k*3.26,.831,.249,.249,.773,OCHRE,IRON)
            b(a*2.942,k*3.26,1.469,.244,.244,.173,ICE,LIGHT)
        b(0,k*3.171,.016,5.49,.113,.032,OCHRE,'Paint')
        for n in range(12):
            s.quad((n-5.5)*.419,k*2.877,.022,.212,.338,OCHRE,'Paint',.51)
    for a in (-1,1):
        u=2.959*a
        b(u,0,.165,.221,6.514,.37,'d79728',IRON)
        b(u,0,.714,.094,6.51,.074,'95a39e',IRON)
        b(u,0,1.178,.122,6.518,.123,OCHRE,IRON)
        b(u,0,1.43,.18,.451,3.26,'36464d',IRON)
        b(a*3.176,0,1.051,.36,.696,2.742,'9f6d27',IRON)
        b(a*3.266,0,1.318,.23,.837,1.59,'24353c',IRON)
        b(a*3.186,0,2.27,.427,.914,.322,ORANGE,IRON)
        for j in (-1,1):
            b(u,j*1.64,.688,.103,.103,1.19,NIGHT,IRON)
            b(u,j*.42,2.83,.369,.392,.331,'435459',IRON)
            b(u,j*.447,2.83,.408,.364,.238,ICE,LIGHT)
            b(u,j*1.69,.373,.217,2.39,.077,'abffed',LIGHT)
            b(a*3.088,j*2.59,-.168,.371,.553,.668,NIGHT,IRON)
        b(a*2.449,0,.021,.102,5.25,.033,OCHRE,'Paint')
        b(u,0,-.509,.323,7.095,.134,'976721',IRON)
    b(0,0,3.021,6.123,.37,.22,OXIDE,IRON)
    b(0,0,2.872,4.66,.244,.091,ICE,LIGHT)
    b(0,0,3.182,5.501,.18,.091,OCHRE,IRON)
    for j in range(6):
        b(0,(j-2.5)*1.14,-.548,6.09,.144,.219,OXIDE,IRON)
    s.text('06',0,1.31,.024,1.459,.917,'e8cf8d','Paint',ground=True)
    s.build('FreightLift',LIFT)


def helipad():
    s=Sculpture()
    b=s.box
    for i in range(24):
        with s.frame(0,0,0,i*tau/24):
            b(0,7.72,.05,.66,.25,.102,NIGHT,IRON)
            b(0,7.72,.122,.43,.135,.051,MINT if i%6 else ICE,LIGHT)
    # Keep both original circular markings. The old lock designation is
    # replaced by one highly legible landing crossbar and pad number.
    for a in (-1,1):
        s.quad(a*1.59,-.54,.066,.98,5.53,'e3e1cb','Stripe')
        s.quad(a*2.914,3.378,.067,2.36,.198,'e3ac4f','Stripe')
        s.quad(a*2.936,-3.89,.067,2.07,.194,'e3ac4f','Stripe')
        for j in (-1,1):
            guard(s,a*27.01,j*23.84,0,1.99)
            guard(s,a*27.8,j*22.17,0,3.35,pi*.5)
            b(a*27.77,j*23.71,.317,.536,.533,.652,NIGHT,IRON)
            marker(s,a*27.77,j*23.71,.65)
            b(a*27.07,j*22.75,.11,.81,.42,.22,OXIDE,IRON)
            b(a*27.07,j*22.75,.264,.67,.288,.135,MINT,LIGHT)
    s.quad(0,-.54,.066,2.204,.948,'e3e1cb','Stripe')
    s.text('06',0,3.718,.066,2.709,1.499,'eac272','Stripe',ground=True)
    s.build('HeliportLights06',(128,211,FLOOR))


def generator():
    """Wrap the left ticket motor and truss footing in a weatherproof genset.

    The camera can see the control panel on the street side, a bolt and vents
    on top, and the muffler and coolant grille from the footbridge. The old
    gate beacon protrudes through the lid. All six indicators use its shader.
    """
    s=Sculpture()
    b=s.box
    yellow='e5a92f'
    steel='47545a'
    black='192329'
    # Anti-vibration skid, fuel reservoir, engine enclosure and lifting cage.
    b(0,.012,.127,2.121,1.618,.248,black,IRON)
    b(0,0,.415,2.012,1.581,.352,'8b6324',IRON)
    b(0,0,1.493,2.093,1.592,1.968,yellow,IRON)
    b(0,0,2.485,2.123,1.644,.148,black,IRON)
    b(0,0,2.568,2.062,1.574,.061,yellow,IRON)
    for a in (-1,1):
        for k in (-1,1):
            u,z=a*1.017,k*.787
            b(u,z,1.352,.113,.116,2.502,black,IRON)
            b(u,z,1.413,.124,.124,1.866,yellow,IRON)
            for y in (.639,1.951):
                b(u,z,y,.132,.132,.096,black,IRON)
        with s.frame(0,a*.833,0,pi if a<0 else 0):
            hazard(s,0,0,.381,1.931)
            b(0,0,2.312,1.984,.082,.227,black,IRON)
            s.text('DIESEL   /   06',0,.053,2.32,1.506,.161,IVORY,SOFT)
            b(-.451,.023,1.362,.924,.108,1.424,black,IRON)
            for j in range(11):
                b(-.451,.088,.746+j*.121,.806,.087,.059,'687575',IRON,lean=.29)
            b(.5,.021,1.362,.786,.113,1.428,steel,IRON)
            b(.5,.084,1.817,.686,.026,.346,black,IRON)
            b(.5,.104,1.885,.579,.022,.111,ICE,SOFT)
            # The existing gate colour switches these six recessed lamps.
            for j in range(6):
                b(.25+j*.1,.103,1.734,.065,.025,.076,'5df3b1','Beacon')
            for j,tint in enumerate(('c65735','76b4a6',OCHRE)):
                x=.264+j*.236
                s.tube((x,.081,1.525),(x,.137,1.525),.077,black,IRON,10)
                s.tube((x,.137,1.525),(x,.154,1.525),.053,tint,'Paint',10)
            b(.502,.092,1.041,.581,.048,.547,yellow,'Paint')
            with s.frame(.502,.122,1.041):
                bolt=[(-.093,.205),(.094,.205),(.012,.047),(.138,.047),
                      (-.086,-.212),(-.022,-.034),(-.147,-.034)]
                for tri in ((0,1,2),(0,2,6),(6,2,5),(5,2,3),(5,3,4)):
                    s.poly([(bolt[i][0],0,bolt[i][1]) for i in tri],black)
        with s.frame(a*1.064,0,0,a*pi*.5):
            b(0,0,1.538,1.368,.069,1.301,black,IRON)
            for j in range(9):
                b(0,.047,.991+j*.131,1.237,.078,.059,'6d7672',IRON,lean=.37)
            b(0,.008,.681,1.331,.065,.221,black,IRON)
            b(0,.049,.683,1.168,.043,.114,'59f6b0','Beacon')
    # Vertical muffler with a slashed exhaust tip and perforated heat guard.
    x,z=.772,.294
    s.cyl(x,z,2.668,.172,.165,black,IRON,12)
    s.cyl(x,z,2.957,.137,.518,steel,IRON,12)
    for j in range(5):
        s.cyl(x,z,2.786+j*.091,.147,.037,black,IRON,12)
    s.cyl(x,z,3.287,.086,.193,'948976',IRON,12)
    s.cyl(x,z,3.389,.061,.018,black,IRON,12)
    # Top-facing cooling slats, warning chevrons and the large station ID
    # are legible in the normal overhead gameplay camera.
    b(-.187,.31,2.612,.519,.668,.047,black,IRON)
    for i in range(6):
        b(-.187,.063+i*.095,2.654,.468,.043,.046,'819091',IRON)
    b(.117,-.384,2.613,1.506,.561,.046,black,IRON)
    s.text('GEN  06',.117,-.384,2.652,1.251,.352,'f7d675',SOFT,ground=True)
    for i in range(6):
        s.quad(-.906,.023+i*.113,2.609,.146,.052,black,'Paint',-.37)
    for j in (-1,1):
        b(.038,j*.734,2.634,1.915,.087,.066,'52efa4','Beacon')
    s.build('EmergencyGenerator06',(123.53,150.39,0))


def read_glb(path):
    with path.open('rb') as f:
        tag,version,length=struct.unpack('<4sII',f.read(12))
        assert tag==b'glTF' and version==2 and length==path.stat().st_size
        n,mode=struct.unpack('<I4s',f.read(8))
        assert mode==b'JSON'
        doc=json.loads(f.read(n))
        n,mode=struct.unpack('<I4s',f.read(8))
        assert mode==b'BIN\x00' and len(doc['buffers'])==1
        raw=bytearray(f.read(n))
        assert len(raw)==n and n%4==0
    return doc,raw


def write_glb(path,doc,raw):
    doc['buffers'][0]['byteLength']=len(raw)
    content=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode('utf-8')
    content+=b' '*(-len(content)%4)
    with path.open('wb') as f:
        f.write(struct.pack('<4sIII4s',b'glTF',2,28+len(content)+len(raw),len(content),b'JSON'))
        f.write(content)
        f.write(struct.pack('<I4s',len(raw),b'BIN\x00'))
        f.write(raw)


def append_to_city(doc,raw,addon,data):
    """Append only the new rigid mesh data, reusing original named materials."""
    ac,view=len(doc['accessors']),len(doc['bufferViews'])
    materials=[m['name'] for m in doc['materials']]
    for chunk in addon['bufferViews']:
        chunk['byteOffset']=chunk.get('byteOffset',0)+len(raw)
        doc['bufferViews'].append(chunk)
    raw.extend(data)
    for attr in addon['accessors']:
        attr['bufferView']+=view
        doc['accessors'].append(attr)
    mesh_id=len(doc['meshes'])
    for mesh in addon['meshes']:
        for segment in mesh['primitives']:
            segment['indices']+=ac
            for k in segment['attributes']:
                segment['attributes'][k]+=ac
            name=addon['materials'][segment['material']]['name']
            segment['material']=materials.index(name)
        doc['meshes'].append(mesh)
    roots=doc['scenes'][doc['scene']]['nodes']
    for node in addon['nodes']:
        assert 'mesh' in node and 'children' not in node and 'matrix' not in node
        node['mesh']+=mesh_id
        roots.append(len(doc['nodes']))
        doc['nodes'].append(node)


def raise_deck(doc,raw):
    materials=[m['name'] for m in doc['materials']]
    nodes={n['name']:n for n in doc['nodes']}
    for name in ['OuterWorks','BreakwaterEquipment']:
        assert nodes[name]['translation']==[128,0,211]
        nodes[name]['translation'][1]=FLOOR
    lock=doc['meshes'][nodes['Lock_06']['mesh']]
    by_name={materials[p['material']]:p for p in lock['primitives']}
    assert len(by_name)==len(lock['primitives'])
    # Retain the exact wave mesh/node to preserve the web renderer's water bounds.
    lock['primitives']=[by_name.pop('Sea')]
    doc['scenes'][doc['scene']]['nodes'].append(len(doc['nodes']))
    doc['nodes'].append(dict(name='HeliDeck_06',translation=[128,FLOOR,211],mesh=len(doc['meshes'])))
    doc['meshes'].append(dict(name='HeliDeck_06',primitives=list(by_name.values())))

    def array(index):
        att=doc['accessors'][index]
        view=doc['bufferViews'][att['bufferView']]
        assert 'byteStride' not in view
        offset=view.get('byteOffset',0)+att.get('byteOffset',0)
        dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[att['componentType']]
        return np.ndarray((att['count'],{'VEC3':3,'SCALAR':1}[att['type']]),dtype,raw,offset)

    # The ground-level bridge used to meet a full, solid deck extension.
    # Shorten only that slab, leaving a real opening for the moving car.
    index=by_name['Steel']['attributes']['POSITION']
    pos=array(index)
    end=np.isclose(pos[:,2],-34.35)&np.isclose(np.abs(pos[:,0]),4.35)
    assert end.sum()==12
    pos[end,2]=-25.93
    doc['accessors'][index].update(min=pos.min(axis=0).tolist(),max=pos.max(axis=0).tolist())
    # Remove only the original 'TIDAL LOCK' / '06' decals, retaining painted
    # edge stripes and the concentric double ring at the landing zone.
    paint=by_name['Stripe']
    pos=array(paint['attributes']['POSITION'])
    faces=array(paint['indices']).reshape(-1,3)
    kept=faces[np.max(pos[faces,1],axis=1)<.06]
    assert len(kept)==264
    faces[:len(kept)]=kept
    doc['accessors'][paint['indices']]['count']=kept.size


def main():
    if not SOURCE.is_file():
        raise FileNotFoundError('Missing untouched source: '+str(SOURCE))
    port()
    circulation()
    lift_shaft()
    freight_lift()
    helipad()
    generator()
    bpy.context.view_layer.update()
    with tempfile.TemporaryDirectory(prefix='fogharbour-06-') as temp:
        addon=Path(temp)/'tower.glb'
        bpy.ops.export_scene.gltf(filepath=str(addon),export_format='GLB',
            export_image_format='NONE',export_vertex_color='ACTIVE',export_animations=False,
            export_cameras=False,export_lights=False,export_yup=True,export_texcoords=True)
        part,data=read_glb(addon)
        city,raw=read_glb(SOURCE)
        raise_deck(city,raw)
        append_to_city(city,raw,part,data)
        lift=next(n for n in city['nodes'] if n['name']=='FreightLift')
        assert lift['translation']==[128,0,181.5] and len(part['nodes'])==6
        staging=HERE/'Harbour.roof.tmp'
        write_glb(staging,city,raw)
        staging.replace(TARGET)
    print('Port Authority 06: added',len(data),'bytes to',TARGET)


if __name__=='__main__':
    main()
