"""Fog Harbor heavy infected, prop and coastal cues, and a 26 s extraction sequence.

Run this file to synthesize seven one-shots and a seamless stereo surf loop, or
supply 'boss', 'props', 'surf' or 'departure' to regenerate a group. Uses intro_sound's local
synthesizer, requiring Python, NumPy and imageio-ffmpeg. No external media.
"""
import sys

import numpy as np

from intro_sound import (SR, TAU, Scene, Take, bass_attack, bowed, clock, cloth,
                         delayed, ease, filtered, metal, random, step, throat, unit,
                         write_ogg)


def cavity(w, hz, width):
    # Formant filter, as a rounded resonance without phase discontinuities.
    n = 1 << (len(w)+clock(.055)-1).bit_length()
    freq = np.fft.rfftfreq(n, 1./SR)
    response = 1./(1.+((freq-hz)/width)**2)
    return np.fft.irfft(np.fft.rfft(w, n)*response, n)[:len(w)]


def bellow(key, seconds, contour, size=1.):
    """Serrated vocal folds through a moving pair of throat resonances."""
    r = Take(key, seconds)
    pitch = r.sweep(*contour)
    pitch *= (1.+.048*r.drift(9.7)+.085*r.drift(22.)+.031*r.drift(83.))
    phase = r.cycles(pitch)
    cycle = phase % 1.
    pulse = np.exp(-17.*cycle)-np.exp(-3.*cycle)*.43
    pulse *= (1.+.43*np.sin(phase*np.pi)+.17*np.sin(phase*TAU/3.))
    pulse += np.sin(TAU*phase)*.12 + np.sin(np.pi*phase)*.065
    pulse *= 1.+r.drift(61.)*.49
    saliva = (.31*r.band(185., 1210.)+.23*r.band(982., 4781.)) * (.21+.92*ease(cycle))
    voice = np.tanh((pulse+saliva*.35)*4.31)
    # Slowly changing jaw opening. Narrow vocal resonances become broad in
    # the louder, open-mouthed part of the roar.
    jaw = (.87+.13*r.drift(5.))*r.window(seconds*.37, seconds*.38)
    def mouth(tones):
        return sum(cavity(voice, freq*size, width*size)*amount
                   for freq, width, amount in tones)
    closed = mouth([(161., 81., 1.14), (330., 51., .71), (735., 97., .46),
                    (1228., 73., .37), (2151., 141., .2)])
    opened = mouth([(219., 133., .83), (534., 119., 1.12), (859., 119., .91),
                    (1501., 126., .46), (2734., 236., .28)])
    raw = closed*(1.-jaw)+opened*jaw
    raw += pulse*.36 + saliva*.23
    tremor = .85+.2*r.drift(33.)+.16*r.drift(11.)+.17*r.drift(5.)
    return filtered(np.tanh(raw*1.82), 41., 6280.)*tremor*r.window(.045, .16*seconds)


def impact(s, key, at, power, pan=0., pitch=1., duration=1.42):
    """Concrete mass, ground displacement, fracture and secondary fragments."""
    r = Take(key, duration)
    centre = r.sine((45.+183.*r.tail(.023, .00024))*pitch, 1.)
    centre += .62*r.sine((78.+121.*r.tail(.049, .002))*pitch, .32)
    boom = (centre+.91*r.band(41., 148.))*r.tail(.168/pitch, .0021)
    slap = r.band(134., 544.)*r.tail(.094, .0019)
    body = np.tanh(1.31*boom+slap)
    s.cue(at, body, power, pan, .23, .08)
    fracture = r.band(376., 2293.)*r.tail(.11, .0031) + .79*r.band(1928., 7149.)*r.tail(.027)
    s.cue(at, np.tanh(2.*fracture), power-2.2, pan, .26)
    gravel = .41*r.band(190., 788.)+.86*r.band(824., 3979.)+.44*r.band(3501., 8498.)
    gravel *= (1.+.47*r.drift(71.)+.31*r.drift(18.))*r.tail(.221, .061)
    s.cue(at+.036, gravel, power-6.7, pan-.15, .23)
    n = round(39*duration)
    for j in range(n):
        size = r.rng.uniform(.38, 1.44)
        rock = Take(key+".stone"+str(j), .136)
        hz = r.rng.uniform(223., 715.)/size
        strike = rock.band(hz*.53, hz*3.9) + rock.band(1197., 5734.)*.69
        strike *= rock.tail(.011*size, .00047)
        ring = rock.modes([(hz, .79, .016), (hz*1.7, .56, .021), (hz*3.02, .41, .018)])
        chip = strike + ring
        dt = .042+r.rng.random()**1.7*(duration-.21)
        bounce = delayed(chip, r.rng.uniform(.037, .071))*.31
        level = power - r.rng.uniform(9.4, 23.) - dt*7.3
        s.cue(at+dt, chip+bounce, level, r.rng.uniform(-.84, .84), .24)


def snarl(key, duration, curve):
    r = Take(key, duration)
    pitch = r.sweep(*curve) * (1.+.11*r.drift(13.)+.041*r.drift(79.))
    phase = TAU*r.cycles(pitch)
    fold = np.sin(phase+.47*np.cos(phase*1.89))
    fold += np.sin(phase*2.03+.8*np.sin(phase*.49))*.69
    fold += .53*np.sin(phase*3.1)+.69*r.band(636., 2569.)
    tear = .53*r.band(1971., 5311.)+.37*r.band(467., 1167.)
    ragged = .66+.21*r.drift(51.)+.48*r.drift(16.)+.13*r.sine(33.)
    return (np.tanh(fold)+tear*.52)*ragged*r.window(.079, duration*.36)


def colossus():
    s = Scene("colossus", 3.25)
    r = Take("inbreath", .349)
    inhale = r.band(132., 468.) + .69*r.band(551., 1857.)
    s.cue(0., inhale*r.window(.216, .126), -25.2, -.17, .28)
    r = Take("threat", 2.92)
    volume = r.sweep((0., .09), (.173, .68), (.377, 1.), (.811, .83), (1.32, .57),
                     (1.46, .68), (1.66, .31), (1.78, .81), (2.2, .38), (2.82, .18))
    voice = bellow("giant", r.d, [(0., 55.), (.241, 113.), (.613, 93.), (.856, 78.),
                                  (1.32, 66.), (1.68, 53.), (1.78, 79.), (2.6, 38.)], .82)
    s.cue(.213, voice*volume, -18.6, r.sweep((.1, -.11), (1.25, .16), (2.84, -.1)), .26, .14)
    grit = throat("jaws", r.d, [(0., 173.), (.24, 247.), (.84, 173.), (1.34, 265.),
                               (1.81, 173.), (2.38, 91.)], 1.14, 1.)
    s.cue(.246, grit*volume**1.36, -28.4, .22, .27, .11)
    yelp = snarl("split", 1.377, [(0., 116.), (.173, 263.), (.327, 322.),
                                 (.647, 218.), (.78, 266.), (1.31, 83.)])
    s.cue(.414, yelp, -23.3, -.22, .24, .09)
    bark = snarl("jaw", .614, [(0., 87.), (.13, 192.), (.41, 154.), (.61, 86.)])
    s.cue(1.934, bark, -26.8, .21, .21, .12)
    grunt = r.sine(43.+r.drift(6.)*7.+r.drift(27.)*2.4)
    grunt = np.tanh(grunt*2.+r.band(39., 110.)*.41)
    s.cue(.23, grunt*volume*r.window(.22, .55), -25.5, 0., .16)
    for i, at in enumerate([.457, 1.98]):
        g = Take("stomp"+str(i), .811)
        beat = g.band(57., 217.) + .57*g.sine(57.+g.tail(.024)*82.)
        s.cue(at, np.tanh(beat*g.tail(.099, .004)), -23.1-2.*i, -.19+.4*i, .34)
    return s.render(.012, .213)


def cast():
    s = Scene("cast", 1.05)
    r = Take("throw", .934)
    whoosh = r.band(74., 283.) + .73*r.band(195., 733.) + .31*r.band(822., 3524.)
    whoosh *= (1.+.16*r.drift(31.))*r.tail(.203, .061)
    spin = r.sine(76.+269.*r.tail(.137, .095))*.57 + .46*r.band(44., 121.)
    swat = r.band(304., 1938.)*r.tail(.049, .019)*.43
    pan = r.sweep((0., -.37), (.156, .16), (.69, .66), (.934, .73))
    s.cue(0., whoosh+swat+spin*r.tail(.234, .074), -21.2, pan, .21)
    stream = r.band(801., 4128.) * (.59+.41*r.sine(6.+r.t*1.4))
    s.cue(.072, stream*r.tail(.24, .164), -27., pan, .12)
    shout = bellow("hurl", .679, [(0., 94.), (.121, 119.), (.234, 107.), (.621, 43.)], .83)
    s.cue(0., shout, -22.9, -.08, .29)
    bark = snarl("hiss", .436, [(0., 164.), (.116, 239.), (.31, 157.), (.433, 91.)])
    s.cue(.008, bark, -27.1, -.24, .21)
    cloth(s, "rag", .006, -.14, -31., .217)
    for i, at in enumerate([.041, .131, .226, .308]):
        rock = Take("dust"+str(i), .19)
        s.cue(at, rock.band(550., 3447.)*rock.tail(.024), -32.-i*.79, .21*i, .18)
    return s.render(.0006, .18)


def crush():
    s = Scene("crush", 1.58)
    impact(s, "smash", 0., -19.5)
    r = Take("return", 1.23)
    thud = .81*r.band(76., 361.) + .46*r.band(568., 1306.)
    s.cue(.136, np.tanh(thud*r.tail(.188, .012)), -25.1, -.17, .19)
    return s.render(.00017, .173)


def fall():
    s = Scene("fall", 3.50)
    voice = bellow("collapse", 2.211, [(0., 123.), (.214, 138.), (.619, 84.),
                                       (.886, 66.), (1.21, 51.), (2.16, 30.)], .93)
    r = Take("last", 2.211)
    breath = r.sweep((0., .82), (.18, .99), (.68, .57), (1.11, .44), (1.19, .19),
                     (1.57, .37), (2.11, .03))
    s.cue(0., voice*breath, -22.1, -.12, .29, .21)
    gasp = snarl("dying", 1.26, [(0., 219.), (.248, 303.), (.44, 231.),
                                (.55, 143.), (.664, 192.), (1.24, 59.)])
    s.cue(.023, gasp, -24.9, .21, .31, .22)
    cloth(s, "ragged", .54, -.21, -26.7, .71)
    impact(s, "falling", 1.18, -20.8, .06, .83, 1.81)
    step(s, "knuckles", 1.36, .39, -25.6, heavy=True)
    step(s, "shoulder", 1.67, -.34, -26.8, heavy=True)
    cloth(s, "settle", 1.73, -.11, -32., .49)
    end = throat("exhale", .973, [(0., 66.), (.27, 54.), (.85, 28.)], .86, .84)
    s.cue(2.09, end, -34., -.21, .34)
    return s.render(.002, .28)


def boss_cues():
    for make, level in [(colossus, -15.3), (cast, -17.1), (crush, -15.), (fall, -16.)]:
        write_ogg(make.__name__, make(), level, 5)


def barrel():
    s = Scene("barrel", 2.)
    r = Take("rupture", 1.91)
    # The initial compression flips into suction as the seam tears open.
    u = r.t/.0021
    front = 3.1*(1.-u)*np.exp(-u)*ease(r.t/.00026)
    tear = (.54*r.band(1270., 6610.)+r.band(318., 1890.))*r.tail(.017, .00036)
    s.cue(0., np.tanh(front+tear), -27.8, 0., .24)
    # Keep the downward kick centred. Its harmonics carry the same punch
    # on small speakers. Leave a gap for a second drum about 130 ms later.
    pitch = 46.+108.*np.exp(-r.t/.023)+9.*r.drift(19.)
    phase = TAU*r.cycles(pitch)
    core = np.sin(phase)+.34*np.sin(2.*phase+.54)+.19*np.sin(3.*phase-.72)
    body = (core+.61*r.band(46., 133.))*r.tail(.093, .004)
    body += .65*r.band(129., 421.)*r.tail(.074, .0024)
    s.cue(.003, np.tanh(1.18*body), -17.5, 0., .11)
    metal(s, "ruptured", .009, -.13, -22.6, .89, .89)
    # The displaced air spreads sideways, followed by the slower fireball.
    for i in range(2):
        q = Take("inferno"+str(i), 1.899)
        side = 2*i-1
        rush = (q.band(167., 796.)+.55*q.band(911., 5431.))*q.tail(.046, .021)
        s.cue(.014+.006*i, rush, -31.2, side*(.2+.69*ease(q.t/.068)), .27)
        plume = q.band(43., 165.)+.63*q.band(218., 918.)+.24*q.band(820., 6262.)
        wave = plume*q.tail(.353, .142)*(.85+.39*q.drift(11.)+.26*q.drift(27.))
        s.cue(.061+.023*i, np.tanh(wave), -26.4, side*.73, .29, .17)
    # Lighter pieces land later and skip, retaining their individual pitch.
    for i, (at, side, size) in enumerate([(.265, .54, 1.61), (.39, -.71, 1.13),
                                         (.585, .82, .68), (.867, -.54, .83),
                                         (1.177, .26, .64), (1.451, -.42, .59)]):
        key = "shrapnel"+str(i)
        metal(s, key, at, side, -27.6-i*.95, 1.68/size, .57*size)
        metal(s, key, at+.064+.037*size, side*1.13, -35.-i*.95, 1.68/size, .31*size)
    for i in range(91):
        p = Take("fleck"+str(i), .098)
        at = .083+r.rng.random()**1.33*1.71
        bright = p.band(2116., 9263.) + .48*p.sine(p.rng.uniform(1362., 5780.))
        snap = p.band(532., 1862.)*p.tail(.008)
        spark = bright*p.tail(.007, .00031) + snap
        s.cue(at, spark, -r.rng.uniform(33., 48.)-5.1*at, r.rng.uniform(-.94, .94), .17)
    return s.render(.00018, .31)


def crates():
    s = Scene("crates", .5)
    r = Take("box", .47)
    # Hollow case flex, three differently tuned planks and a rain of splinters.
    box = r.band(106., 337.)*r.tail(.048, .0014) + r.band(296., 1481.)*r.tail(.026, .001)
    box += r.modes([(147., .61, .046), (307., .51, .033), (409., .32, .026)])
    s.cue(0., np.tanh(box), -22., 0., .13)
    for i, at in enumerate([.006, .037, .088, .143]):
        b = Take("break"+str(i), .249)
        wood = b.band(406., 2087.)*b.tail(.021, .00037)
        wood += .67*b.band(2391., 9784.)*b.tail(.012, .00018)
        wood += b.modes([(287., .6, .038), (718., .42, .018), (1358., .23, .014)],
                        b.rng.uniform(.71, 1.17))
        s.cue(at, np.tanh(wood), -22.5-i*1.2, (-1 if i%2 else 1)*.31, .15)
    for i in range(29):
        b = Take("split"+str(i), .089)
        snap = (b.band(759., 4110.)+.64*b.band(4127., 10003.))*b.tail(b.rng.uniform(.003, .011))
        at = r.rng.uniform(.026, .399)
        s.cue(at, snap, -r.rng.uniform(25., 34.)-at*17., r.rng.uniform(-.83, .83), .12)
    return s.render(.00013, .071)


def prop_cues():
    write_ogg("barrel", barrel(), -16.2, 5)
    write_ogg("crates", crates(), -18.7, 5)


def seawall(s, name, at, duration, level):
    """Distant water under the more localized sound of each breaking crest."""
    for i in range(2):
        r = Take(name+str(i), duration)
        swell = r.band(43., 194.)*.71 + r.band(159., 614.)*.89
        fizz = r.band(459., 1876.)*.48 + r.band(1738., 7031.)*.22
        level_mod = .78+.27*r.drift(.74)+.12*r.drift(3.06)+.04*r.drift(19.)
        wave = swell*level_mod + fizz*(.81+.24*r.drift(1.53)+.11*r.drift(34.))
        s.cue(at, wave*r.window(.19, min(.91, duration*.39)), level, -.85+i*1.7, .041)


def breaker(s, name, at, pan, level, scale=1., dock=True):
    """One swell hits the wall at 'at'. Turbulence and backwash trail the impact."""
    lead = .534*scale
    r = Take(name, 2.79*scale)
    windup = r.sweep((0., .0), (.15*scale, .24), (lead, 1.), (lead+.17, .84),
                     (lead+.41*scale, .38), (r.d-.36, .065), (r.d, 0.))
    current = r.band(41., 216.) + .59*r.band(173., 652.) + .19*r.band(439., 1501.)
    current *= windup*(.83+.23*r.drift(3.61)+.16*r.drift(39.))
    s.cue(at-lead, current, level-2.1, pan*.79, .081)
    # Air trapped between a wave face and the steel sheet piles rings low.
    if dock:
        h = Take(name+".wall", .687*scale)
        throat = h.band(62., 336.)+.29*h.sine(78.+112.*h.tail(.06, .009))
        wall = throat*h.tail(.13*scale, .026)
        wall += (.91*h.band(249., 1217.)+.52*h.band(1112., 4940.))*h.tail(.086, .007)
        s.cue(at, np.tanh(wall), level-1.3, pan, .18)
    # The lip curls first at one end, then spills across the listener.
    for i in range(3):
        q = Take(name+".foam"+str(i), (1.89-.073*i)*scale)
        offset = r.rng.uniform(.019, .063) + i*.114*scale
        side = pan*(1.-i*.71)
        foam = q.band(123., 532.)*.59 + q.band(366., 1817.)*.94
        foam += q.band(1406., 4431.)*.59 + q.band(4248., 10591.)*.29
        flow = .75+.24*q.drift(6.)+.26*q.drift(19.)+.14*q.drift(72.)
        foam *= flow*q.tail((.57+.044*i)*scale, .104+.127*i)
        s.cue(at+offset, foam, level-3.2-i*1.1, side, .059)
        # Entrained bubbles make brief upward chirps of different sizes.
        spray = np.zeros_like(q.t)
        t = q.t[:clock(.054)]
        for _ in range(187):
            hz = q.rng.uniform(246., 1573.)
            k = clock((q.d-.066)*q.rng.random()**1.49)
            tone = np.sin(TAU*hz*t*(1.+q.rng.uniform(1., 9.)*t))
            tone *= np.exp(-t*q.rng.uniform(82., 247.))
            spray[k:k+len(t)] += tone*q.rng.uniform(.07, 1.)
        spray *= q.window(.06, .49)
        s.cue(at+offset, spray, level-14.3-i*.53, side, .08)
    # Drawdown over the stones softens and briefly re-exposes the foam.
    b = Take(name+".pull", 1.22*scale)
    reflux = .7*b.band(234., 729.)+.63*b.band(719., 2424.)+.56*b.band(2524., 7956.)
    baffle = .74+.25*b.drift(7.)+.19*b.drift(34.)
    s.cue(at+.87*scale, reflux*baffle*b.window(.51*scale, .59*scale), level-7.7,
          b.sweep((0., -.48*pan), (b.d, pan)), .03)


def surf():
    # Blend the two-second return into the beginning using equal-power gains.
    s = Scene("surf", 20.)
    seawall(s, "distant", 0., 20., -36.3)
    for i, (t, side, level, scale, dock) in enumerate([
        (.86, -.67, -31.8, .94, True), (2.92, .78, -34.6, .78, False),
        (4.21, .49, -30.1, 1.13, True), (5.17, -.81, -34.2, .67, True),
        (7.62, -.31, -31.1, .95, False), (8.87, .84, -34.6, .73, True),
        (10.53, -.74, -29.7, 1.21, True), (12.61, -.26, -35.3, .74, False),
        (14.08, .61, -31.8, 1.06, True), (15.87, -.53, -34.8, .8, False),
        (17.41, .62, -32.4, 1.08, True),
    ]):
        breaker(s, "swell"+str(i), t, side, level, scale, dock)
    x = s.render(.019, .062)
    n = clock(2.)
    a = np.linspace(0., TAU/4., n)[:, None]
    x[:n] = x[:n]*np.sin(a) + x[-n:]*np.cos(a)
    return x[:-n].copy()


def waterfront(s):
    seawall(s, "quay", 0., 6.35, -39.2)
    for i, (t, side, level, scale, dock) in enumerate([
        (.76, -.73, -33.7, .86, True), (1.68, .62, -33.1, .96, False),
        (2.72, .74, -31.4, 1.12, True), (4.16, -.58, -32.4, .83, True),
        (4.67, .36, -36.6, .78, False), (15.16, -.62, -31.8, .95, False),
        (16.19, .69, -32.1, .84, True), (17.04, -.57, -34.6, .71, False),
    ]):
        breaker(s, "cliff"+str(i), t, side, level, scale, dock)
    seawall(s, "after", 24.91, 1.09, -41.6)


def rotors(s):
    """KITE 71 has a five-blade main rotor and a four-blade anti-torque rotor."""
    r = Take("kite", 19.)
    # Small RPM changes at touchdown and collective increase. Applying Doppler
    # to the shared clock keeps successive blade impulses and sidebands aligned.
    rpm = r.sweep((0., 290.), (4.38, 291.), (5.75, 284.), (6.49, 278.),
                  (10., 278.), (10.61, 282.), (11.81, 294.), (12.7, 297.), (14., 292.))
    speed = r.sweep((0., 1.074), (2.76, 1.051), (4.29, 1.018), (5.69, 1.),
                    (11.4, 1.), (13.67, .994), (14.64, .961), (17., .926), (19., .918))
    close = r.sweep((0., .13), (1.38, .28), (3.31, .73), (4.83, 1.),
                    (5.69, .87), (6.53, .59), (9.64, .64), (10.04, .57),
                    (10.13, .34), (10.63, .36), (11.44, .86), (12.58, 1.14),
                    (14.27, 1.02), (14.77, .66), (16.14, .46), (17.91, .22), (19., .137))
    pan = r.sweep((0., -.46), (2.67, -.23), (4.7, .07), (5.79, .08), (8.3, -.07),
                  (10.71, .05), (13.6, -.07), (15.78, .24), (18.97, .44))
    rush = r.sweep((0., .14), (3.11, .43), (4.87, .98), (5.48, 1.16), (6.71, .58),
                   (9.98, .61), (10.12, .24), (10.69, .39), (11.77, 1.06), (12.41, 1.22),
                   (14.62, .83), (16.28, .23), (18.98, .076))
    flow = r.sweep((0., 1.), (5.1, .993), (6.8, .881), (10.27, .884), (11.72, 1.077),
                   (12.87, 1.11), (14.48, 1.03), (18.53, .987))
    rotor_field(s, r, 0., rpm, speed, close, pan, rush, flow)


def rotor_field(s, r, offset, rpm, speed, close, pan, rush, flow, gain=0.):
    hz = (rpm/60.)*speed*(1.+.0031*r.drift(3.8)+.0011*r.drift(21.))
    rev = r.cycles(hz)
    blade = 5.*rev + .016*r.drift(31.) + .009*r.drift(86.)
    d = blade % 1.
    # Interacting blade vortices make a pressure doublet. Blade imbalance
    # accents one beat per revolution; the irregular envelope breaks up the tone.
    blast = (np.exp(-((d-.219)/.071)**2)-.76*np.exp(-((d-.334)/.119)**2))
    flap = .77+.43*np.cos(TAU*rev+.38)+.21*np.cos(2.*TAU*rev)+.19*r.drift(43.)
    slap = (.27+.73*np.exp(-((d-.344)/.174)**2))*flap
    rise = .92+.13*r.drift(1.7)+.084*r.drift(23.)
    low = .88*np.sin(2.*TAU*blade+.8)+.51*np.sin(3.*TAU*blade)
    low += .34*np.sin(4.*TAU*blade-1.)+.17*np.cos(6.*TAU*blade-.47)
    rattle = r.band(78., 311.) + .54*r.band(282., 1078.) + .16*r.band(1073., 3114.)
    hub = np.tanh(1.27*blast*flap+.46*low*flap+.73*rattle*slap)
    s.cue(offset, hub*rise*close, -26.1+gain, pan, .15, .028)
    s.cue(offset, r.band(51., 171.)*slap*close*rise, -29.1+gain, pan*.51, .23)
    # Rotor downwash spreads to both ears as the turbine approaches.
    for side in (-1., 1.):
        turbulent = .86*r.band(91., 378.)+.53*r.band(324., 1217.)+.184*r.band(1213., 6037.)
        wind = turbulent*(.68+.31*slap+.26*r.drift(14.)+.15*r.drift(4.3))
        s.cue(offset, wind*rush, -34.1+gain, .78*side, .12)
    tail_phase = TAU*r.cycles(hz*6.014*4.+.634*r.drift(6.))
    tail = (.72*np.sin(tail_phase)+.54*np.sin(2.*tail_phase+.6)+.39*np.sin(3.*tail_phase))
    tail += .52*r.band(267., 1316.)
    tail *= .76+.21*np.cos(TAU*rev)+.17*r.drift(11.)
    s.cue(offset, tail*close, -35.1+gain, pan-.17, .16)
    # Independent turbines have slightly different free shaft speeds.
    for i in range(2):
        turbine = (387.+i*3.8)*speed*flow*(1.+.0021*r.drift(7.)+.0042*r.drift(2.7))
        whine = (.51*r.sine(turbine)+.29*r.sine(turbine*2.021)+.18*r.sine(turbine*3.74))
        whine += .41*r.band(583., 1940.) + .39*r.band(2105., 6438.)
        s.cue(offset, whine*rush, -41.8+gain, pan-.27+.54*i, .11)


def evacuation(s):
    # Footfall and loose equipment move up the ramp before the cabin latches.
    for i, (at, pan, level, surface) in enumerate([
        (6.50, -.34, -33., "wet"), (6.81, -.29, -31., "wet"),
        (7.12, -.17, -31., "wet"), (7.46, -.13, -30.4, "wet"),
        (7.83, .03, -31.8, "wet"), (8.18, .12, -31., "wet"),
        (8.47, .14, -28.8, "wet"), (8.80, .21, -26.7, "steel"),
        (9.21, .19, -28.7, "steel"), (9.51, .16, -30.7, "steel"),
    ]):
        step(s, "ramp"+str(i), at, pan, level, surface, True)
        cloth(s, "bag"+str(i), at-.09, pan, level-6.3, .237)
    for n, at in enumerate([6.86, 7.52, 8.51, 9.28]):
        metal(s, "kit"+str(n), at, .21*n-.33, -36., 2.83, .31)
    for i, at in enumerate([5.723, 5.821]):
        p = Take("strut"+str(i), .68)
        land = (p.band(44., 174.) + .41*p.band(350., 1213.))*p.tail(.141, .006)
        s.cue(at, np.tanh(land), -26.9, -.21+i*.57, .19)
        metal(s, "leg"+str(i), at+.019, -.21+i*.57, -31.9, .83, .68)
    r = Take("door", .51)
    rails = .58*r.band(129., 591.)+.63*r.band(531., 1862.)+.39*r.band(1731., 5964.)
    rails *= (.71+.34*r.drift(25.))*r.window(.18, .071)
    s.cue(9.51, rails, -29.9, r.sweep((0., .41), (.51, -.16)), .21)
    metal(s, "shut", 10., -.073, -22.6, .84, 1.22)
    metal(s, "latch", 10.101, -.16, -28.1, 1.58, .684)
    lock = r.sine(57.+208.*r.tail(.03))+r.band(54., 143.)
    s.cue(10.008, np.tanh(lock*r.tail(.092)), -24.3, 0., .19)
    for i in (0, 1):
        sea = Take("surf"+str(i), 4.39)
        wind = sea.band(84., 369.)+.63*sea.band(259., 879.)+.23*sea.band(1102., 6553.)
        s.cue(14.61, wind*(.81+.19*sea.drift(1.31))*sea.window(1.84, .114),
              -36.7, -.83+i*1.66, .08)


def departure_score(s):
    # Return to the prologue's low string timbre and leave the last chord open.
    for i, (at, duration, root, upper, gain) in enumerate([
        (.02, 4.31, 41.203, 164.81, -35.7), (2.61, 4.08, 49., 196., -34.8),
        (5.14, 3.72, 55., 220., -34.3), (7.67, 4.12, 61.735, 246.94, -33.1),
        (10.41, 4.52, 41.203, 329.63, -32.1), (13.08, 4.02, 49., 293.66, -32.),
        (15.72, 3.26, 55., 277.18, -30.8), (17.53, 1.456, 61.735, 261.63, -32.),
    ]):
        key = "depart"+str(i)
        bass = bowed(key+"bass", duration, root, .77, .417)
        lead = bowed(key+"lead", duration, upper, .34, .7)
        s.cue(at, bass, gain, -.17, .01, .35)
        s.cue(at, lead, gain-4.1, .22, 0., .49)
        if i < 7:
            attack = bass_attack(key+"pick", 2.71, root)
            s.cue(at+.036, attack, gain-2.31, -.03, .02, .28)
        if i >= 4:
            counter = bowed(key+"viola", duration, upper*.749, .23, .94)
            s.cue(at, counter, gain-6.1, -.31, .0, .56)
    r = Take("white", 1.68)
    suction = r.band(83., 413.) + .52*r.band(312., 1192.) + .31*r.band(1520., 6700.)
    s.cue(17.32, suction*r.window(1.62, .042), -34.3, .0, .11)
    # Let the overexposed frame erase both direct sound and the reverb input.
    n = clock(18.939)
    off = clock(19.)
    gain = ease(np.linspace(1., 0., off-n))
    s.out[n:off] *= gain[:, None]
    for send in s.sends:
        send[clock(18.76):off] *= ease(np.linspace(1., 0., off-clock(18.76)))


def descent(s):
    """A distant streak crosses the night sky and disappears into the flash."""
    r = Take("streak", 1.93)
    pan = r.sweep((0., -.62), (.63, -.38), (1.46, -.08), (1.93, .021))
    pitch = r.sweep((0., 1406.), (.371, 1298.), (.823, 1193.), (1.19, 1026.),
                    (1.635, 846.), (1.88, 728.), (1.93, 581.))
    pitch *= 1.+.0041*r.drift(13.)+.0017*r.drift(97.)
    air = r.sine(pitch)+.41*r.sine(pitch*1.041)+.21*r.sine(pitch*2.07)
    air += .51*r.band(714., 2441.)+.19*r.band(2082., 5894.)
    bend = r.sweep((0., .012), (.371, .46), (1.028, .88), (1.51, 1.), (1.91, .49))
    s.cue(17.05, air*bend*r.window(.264, .119), -34.4, pan, .067)
    rumble = r.band(62., 297.)+.56*r.band(274., 814.)+.32*r.sine(83.+pitch*.046)
    s.cue(17.05, rumble*r.window(1.796, .079), -32.7, pan*.72, .097)


def shockwave(s):
    # Negative space between the flash and the arrival of the pressure front.
    r = Take("flash", 1.75)
    dip = (r.sine(46.+127.*r.tail(.019))+.34*r.sine(98.+84.*r.tail(.041)))
    s.cue(19.086, dip*r.tail(.123, .007), -30.7, .0, .04)
    for n in (0, 1):
        tone = r.sine((2351.+n*7.) - 37.*r.t + 3.*r.drift(4.6))
        tone += .29*r.sine(3187.-r.t*14.)
        air = r.band(1034., 6171.)*.19 + r.band(185., 813.)*.12
        s.cue(19.102, (tone+air)*r.tail(.749, .052)*r.window(.027, .34), -43.1,
              -.67+n*1.34, 0.)
    r = Take("vacuum", .376)
    draw = r.band(101., 408.) + .27*r.band(478., 1342.)
    s.cue(20.414, draw*r.window(.35, .019), -37.1, 0., .0)
    r = Take("front", 5.2)
    t = r.t
    # Immediate crack, the displaced air mass and the broader secondary wall.
    primary = r.sine(38.+135.*r.tail(.038, .001), .23) + .63*r.band(38., 111.)
    primary += .48*r.sine(73.+64.*r.tail(.07)) + .31*r.band(119., 239.)
    body = primary*r.tail(.468, .0031)
    crack = (.69*r.band(245., 1378.)+.47*r.band(1723., 7408.))*r.tail(.107, .00043)
    s.cue(20.8, np.tanh(1.91*(body+crack)), -23.1, .0, .24, .25)
    release = r.sweep((.0, .0), (.052, .61), (.31, 1.), (.89, .83),
                      (1.46, .76), (2.12, .69), (2.51, .47), (3.37, .32), (5.2, .0))
    for n in range(2):
        shear = r.band(39., 164.)+.66*r.band(151., 546.)+.21*r.band(541., 1801.)
        shear += r.band(1695., 7041.)*.18*np.exp(-t/.673)
        shear *= (.78+.31*r.drift(4.6)+.22*r.drift(19.8))*release
        s.cue(20.8, np.tanh(shear), -28.6, -.84+n*1.68, .16, .16)
    for i, (at, pan, level, f) in enumerate([
        (20.886, -.34, -24.9, 73.), (21.087, .51, -26.1, 59.),
        (21.416, -.66, -26.3, 47.), (21.711, .18, -27.9, 67.),
        (22.14, -.31, -29.1, 51.), (22.78, .41, -32.1, 48.),
    ]):
        p = Take("wave"+str(i), 2.67)
        boom = (p.sine(f+p.tail(.073)*57.)+p.band(43., 207.))*p.tail(.48, .021)
        grit = p.band(245., 748.)*p.tail(.31, .031)+.39*p.band(983., 3861.)*p.tail(.12, .001)
        s.cue(at, np.tanh(boom+grit*.56), level-1.34, pan, .19, .21)
    # Fine material reaches the listener after the first wall of air.
    rand = random("debris")
    for i in range(75):
        p = Take("grain"+str(i), .214)
        dt = .127+rand.random()**1.8*2.49
        f = p.rng.uniform(1330., 3911.)
        glass = p.modes([(f, .34, .031), (f*1.233, .26, .022), (f*2.063, .17, .018)])
        snap = .86*p.band(723., 5357.)*p.tail(.029)
        s.cue(20.8+dt, glass+snap, rand.uniform(-54., -40.)-3.9*dt,
              rand.uniform(-.92, .92), .21)
    p = Take("tail", 3.1)
    note = .61*p.sine(41.203) + .43*p.sine(82.48) + .23*p.sine(123.47)
    s.cue(22.9, note*p.window(.76, 1.96), -34.4, 0., 0., .37)


def cabin(s):
    """A broadside shock, loose cargo shifting, and a short rotor alarm."""
    # Excite the airframe just after the pressure front. The low panel modes
    # outlast the initial clunk; loose objects strike on each roll reversal.
    r = Take("buckled", 1.12)
    panel = r.modes([(76., .91, .27), (146., .64, .23), (208., .69, .17),
                     (364., .46, .11), (559., .30, .29), (1094., .19, .094)])
    dent = r.band(103., 416.)*r.tail(.091, .004)+.52*r.band(459., 1518.)*r.tail(.036)
    skin = np.tanh((panel+dent)*1.17)
    s.cue(20.815, skin, -22.3, -.12, .11)
    s.cue(20.889, filtered(skin, 92., 1128.), -27.8, .34, .13)
    # Luggage slides along the floor, hitting the runner on the far side.
    for i, (t, side, gain, size) in enumerate([
        (20.987, .64, -24.6, .79), (21.272, -.72, -26.8, .72),
        (21.737, .51, -28.3, .87), (22.197, -.47, -29.6, .76),
        (22.686, .41, -32., .66), (23.109, -.27, -35.1, .52),
    ]):
        part = Take("case"+str(i), .354)
        knock = part.band(117., 539.) + .52*part.band(582., 2014.)
        knock *= part.tail(.062, .004)
        rail = part.modes([(229., .41, .095), (691., .24, .129),
                           (1401., .17, .085)], 1./size)
        s.cue(t, np.tanh(knock+rail), gain, side, .11)
        drag = part.band(228., 1307.)+.39*part.band(1180., 4476.)
        drag *= part.window(.153, .117)*(.69+.22*part.drift(29.))
        s.cue(t-.178, drag, gain-4.7, part.sweep((0., -.55*side), (.19, side)), .07)
        for j in range(3):
            offset = part.rng.uniform(.006, .047)+j*.053
            metal(s, "buckle%d.%d"%(i, j), t+offset, side*.92,
                  gain-3.8-2.4*j, part.rng.uniform(1.44, 2.36), size*.39)
    # End the alert just before the pilot recovers control.
    for i, at in enumerate([21.62, 22.037, 22.454]):
        p = Take("caution"+str(i), .224)
        tone = p.sine(851.)+.49*p.sine(1278.)+.117*p.sine(2554.)+.028*p.band(640., 2640.)
        buzzer = np.tanh(tone*1.24)*p.window(.014, .037)
        buzzer += .19*delayed(buzzer, .017) + .083*delayed(buzzer, .048)
        s.cue(at, buzzer, -25.7-i*.61, .133, .083)
    metal(s, "correct", 23.079, .137, -36.1, 1.47, .45)


def recovery(s):
    """Rotor droop, recovery and a close pass centred at 25.390 seconds."""
    start = 20.8
    r = Take("recover", 5.1)
    # Differentiate the phase animation of LiftRotor in airlift.gd so its
    # five pressure beats per revolution slow down with the visible aircraft.
    u = np.clip((r.t-.04)/2.24, 0., 1.)
    rpm = 60.*(4.756+.022*4.7*np.cos((r.t+start)*4.7)-(.98*6./2.24)*u*(1.-u))
    shake = r.sweep((0., .18), (.33, 1.), (1.86, .79), (2.43, .34), (3.54, 0.))
    rpm *= 1.+shake*(.012*r.drift(11.)+.009*r.sine(4.2))
    flow = r.sweep((0., 1.), (.85, .821), (1.61, .792), (2.14, .828),
                   (2.61, .938), (3.21, 1.09), (3.93, 1.035), (5.1, 1.021))
    dt = r.t + start - 25.39
    # Approach along a straight path past the microphone. Projection onto
    # the line of sight gives a smooth Doppler turn at closest approach.
    along = dt*62.
    distance = np.hypot(8.4, along)
    passing = ease((r.t-3.66)/.55)
    approach = passing*8.4/distance
    speed = 343./(343.+62.*along/distance*passing)
    pan = (.17*r.sine(1.12)*shake+.09*r.drift(2.)*shake) + .32*along/distance*passing
    flight = r.sweep((0., .09), (.36, .41), (1.14, .35), (1.58, .47),
                     (2.06, .39), (2.61, .62), (3.53, .76), (4.1, .67), (4.91, .14))
    fade = r.window(.119, .296)
    close = (flight*(1.+.27*r.drift(16.)*shake)+1.39*approach)*fade
    rush = (flight*(.91+.44*shake)+1.27*approach)*fade
    rotor_field(s, r, start, rpm, speed, close, pan, rush, flow, -.1)
    # A pair of directional turbine tones cut through the last of the rumble.
    turbine = (.54*r.sine(speed*flow*347.)+.37*r.sine(speed*flow*697.)
               + .17*r.sine(speed*flow*1071.)+.23*r.band(522., 1356.))
    s.cue(start, turbine*(flight+1.04*approach)*fade, -31.4, pan, .072)
    slots = r.cycles(rpm*speed/12.)
    rotor_pitch = (.59*np.sin(9.*TAU*slots+.45)+.51*np.sin(13.*TAU*slots)
                   + .29*np.sin(19.*TAU*slots-.61)+.173*np.sin(27.*TAU*slots))
    rotor_pitch *= (.79+.19*np.cos(TAU*slots/5.)+.14*r.drift(23.))
    s.cue(start, rotor_pitch*approach**.61*fade, -34.3, pan, .079)
    # The compressor whine becomes exposed as the aircraft passes overhead.
    # A quieter second shaft and its sideband trace the same pitch reversal.
    hot = speed*flow*(1.+.0023*r.drift(12.))
    whistle = .73*r.sine(574.*hot)+.52*r.sine(591.*hot)+.35*r.sine(918.*hot)
    whistle *= .88+.11*np.cos(TAU*slots)+.05*r.drift(28.)
    s.cue(start, whistle*approach**.76*fade, -32.6, pan, .059)
    for j, side in enumerate([-.84, .84]):
        gust = .62*r.band(47., 219.) + .79*r.band(151., 549.) + .52*r.band(512., 1874.)
        gust += .26*r.band(2126., 8712.)
        gust *= (.91+.21*r.drift(11.)+.128*r.drift(39.))
        # Most of the displaced air follows the nose past the listener.
        crossing = np.exp(-((dt-.009-j*.035)/(.149+j*.043))**2)
        s.cue(start, gust*crossing*fade, -33.6, side, .09)


def departure():
    s = Scene("departure", 26.)
    rotors(s)
    evacuation(s)
    waterfront(s)
    descent(s)
    departure_score(s)
    shockwave(s)
    cabin(s)
    recovery(s)
    return s.render(.23, .176)


if __name__ == "__main__":
    selection = sys.argv[1:]
    valid = {"boss", "props", "surf", "departure"}
    if set(selection)-valid:
        raise SystemExit("usage: python finale_sound.py [boss] [props] [surf] [departure]")
    if not selection or "boss" in selection:
        boss_cues()
    if not selection or "props" in selection:
        prop_cues()
    if not selection or "surf" in selection:
        write_ogg("surf", surf(), -19., 4)
    if not selection or "departure" in selection:
        write_ogg("departure", departure(), -20.1, 5)

