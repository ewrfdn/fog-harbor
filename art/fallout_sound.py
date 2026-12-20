"""A separate city-evacuation failure cue, with no aircraft or cockpit stems."""
from intro_sound import Scene, Take, write_ogg, bass_attack, bowed
from finale_sound import descent, shockwave, impact
import numpy as np

class TimedStem:
    def __init__(self,scene,offset):
        self.scene=scene
        self.offset=offset
    def cue(self,at,*v):
        self.scene.cue(at-self.offset,*v)

def score():
    s=Scene("fallout",10.)
    # The same skyline impact is observed from a stationary point closer to the city.
    descent(TimedStem(s,16.69))
    shockwave(TimedStem(s,16.86))
    for i,side in enumerate((-.63,.68)):
        air=Take("wet avenue "+str(i),2.3)
        rush=air.band(83,324)+.42*air.band(680,2560)+.24*air.band(4200,9510)
        s.cue(0.,rush*air.window(.17,.24),-35.,side,.32)
        sideband=Take("district sirens "+str(i),2.31)
        sweep=sideband.sweep((0.,329.),(.6,439.),(1.68,516.),(2.18,534.),(2.31,499.))
        pitch=sweep*(1.+.006*np.sin(sideband.t*18.)+.013*i)
        w=sideband.sine(pitch)+.46*sideband.sine(pitch*1.494)+.27*sideband.sine(pitch*2.004)
        s.cue(.0,np.tanh(w)*sideband.window(.48,.109),-36.3,side,.36,.24)
        storm=Take("dead city "+str(i),5.82)
        r=storm.band(44.,176.)+.44*storm.band(280.,412.)+.13*storm.band(830.,1466.)
        s.cue(4.16,r*storm.window(.31,1.14)*(1.+.11*storm.drift(13.)), -31.8,side,.24,.32)
    s.cue(.02,bass_attack("terminal gate",2.23,40.72),-31.,.0,.14,.11)
    for j,t in enumerate((4.67,5.24,5.83,6.94,7.49)):
        impact(s,"masonry"+str(j),t,-37-j*1.77,(-1)**j*.46,.63+.092*j,.93)
    for i,f in enumerate([55.,82.41,103.826]):
        s.cue(6.+i*.127,bowed("quarantine"+str(i),3.51,f,.31,.62),-35.8-.65*i,i*.36-.35,.0,.23)
    return s.render(.122,.41)

if __name__=="__main__":
    write_ogg("fallout",score(),-20.1,5)
