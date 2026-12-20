"""Fog Harbor weapon reports, receiver actions, brass, and urban reflections.

Run with Python, NumPy and imageio-ffmpeg. No samples. Render mono PCM for
low-latency playback at variable pitch. Also checks expected and elevated
fire rates against the game's voice gains.
"""
import wave

import numpy as np

from intro_sound import OUT, SR, Take, clock, db, delayed, ease, filtered, loudness, random


def mechanism(r, ratio=1.):
    strike = r.band(683., 4293.) * r.tail(.0116, .00017)
    snap = r.band(2394., 9218.) * r.tail(.0054, .00009)
    steel = r.modes([(516., .52, .024), (784., .48, .019), (1419., .28, .018),
                     (2791., .21, .021), (3551., .24, .017)], ratio)
    return np.tanh(.81*strike + .75*snap + steel)


def brass(r, at, level, ratio=1.):
    # A brief, decaying high reflection reads as a casing even on mono speakers.
    ring = r.modes([(1630., .32, .031), (2398., .38, .042), (3311., .23, .033),
                    (4502., .18, .023), (6221., .13, .016)], ratio)
    ring += r.band(1211., 7160.)*r.tail(.005)*.83
    return level*(delayed(ring, at) + .45*delayed(ring, at+.0523))


def crack(r, factor):
    # Bright pressure edge, shallow rarefaction and two staggered muzzle returns.
    phase = r.t/(.00061*factor)
    front = 1.56*(1.-phase)*np.exp(-phase)
    front += .77*r.band(2391., 10621.)*r.tail(.0042*factor, .00009)
    body = r.band(493., 3741.)*r.tail(.021*factor, .00041)
    body += .83*r.band(231., 1037.)*r.tail(.031*factor, .00059)
    burst = np.tanh(1.68*front+.87*body)
    return burst + .21*delayed(burst, .0027) - .16*delayed(burst, .0053)


def street(r, x, taps, level, decay, first):
    # First-order facade returns, followed by a denser diffuse tail. Reflections
    # lose top end more quickly and arrive at different times for each weapon.
    reply = filtered(x, 133., 4100.)
    out = x + sum(delayed(reply, at)*gain for at, gain in taps)
    murmur = (.67*r.band(84., 364.)+.58*r.band(367., 1164.)+.34*r.band(1114., 3842.))
    murmur *= (.83+r.drift(53.)*.34+r.drift(21.)*.29) * r.tail(decay, .019)
    out += delayed(murmur, first)*level
    return out


def rifle():
    r = Take("hawser", .584)
    chamber = r.band(116., 411.) * r.tail(.039, .0014)
    barrel = r.sine(104.+141.*r.tail(.014, .0003), .34) * r.tail(.042, .0015)
    pressure = .64*r.band(53., 188.) * r.tail(.062, .002)
    pulse = 1.61*crack(r, 1.) + .83*chamber + barrel + pressure
    bang = np.tanh(pulse*1.14)
    wet = street(r, bang, [(.0273, -.171), (.051, .239), (.0937, .14),
                           (.157, -.073), (.221, .037)], .157, .119, .026)
    slide = r.band(998., 5880.)*r.tail(.018, .015)
    wet += .335*delayed(mechanism(r, 1.12), .043)
    wet += .126*delayed(slide, .056) + .284*delayed(mechanism(r, .93), .0924)
    wet += brass(r, .149, .134, 1.091)
    return wet


def shotgun():
    r = Take("breakwater", .931)
    cone = r.band(89., 412.)*r.tail(.071, .00091)
    cone += .58*r.band(311., 1704.)*r.tail(.063, .0019)
    pressure = r.sine(58.+148.*r.tail(.033, .0004), .51) * r.tail(.103, .0024)
    pressure += .63*r.band(45., 153.) * r.tail(.092, .004)
    wide = crack(r, 1.48) + .69*delayed(crack(r, 1.26), .0091)
    bang = np.tanh((.91*cone + 1.24*pressure + 1.42*wide)*1.14)
    wet = street(r, bang, [(.042, -.162), (.0715, .29), (.1216, -.203),
                           (.173, .117), (.244, .081), (.319, -.046)], .213, .197, .043)
    # The slide opens after the blast, locks before the next full-rate shot.
    slide = (.52*r.band(347., 1281.)+.54*r.band(1314., 7261.)) * r.tail(.052, .035)
    stroke = .31*delayed(slide, .109) + .29*delayed(slide, .194)
    stroke += .46*delayed(mechanism(r, .69), .167)
    stroke += .54*delayed(mechanism(r, .83), .248)
    stroke += .24*delayed(mechanism(r, 1.03), .2617)
    latch = r.modes([(317., .69, .019), (528., .52, .029), (867., .56, .011)])
    stroke += .29*delayed(latch, .171) + .38*delayed(latch, .254)
    wet += stroke + .18*delayed(stroke, .049)
    return wet + brass(r, .327, .117, .74)


def gatling():
    r = Take("capstan", .218)
    body = (r.band(159., 728.)+.71*r.band(75., 253.))*r.tail(.018, .00082)
    kick = r.sine(115.+214.*r.tail(.009, .0002), .56)*r.tail(.024, .0014)
    blast = np.tanh((1.19*crack(r, .57) + .84*body + kick)*1.17)
    wet = street(r, blast, [(.0221, .19), (.041, -.108), (.0791, .067),
                            (.1161, .029)], .092, .057, .014)
    motor = r.modes([(211., .52, .032), (411., .54, .022), (791., .23, .026)])
    wet += .35*motor + .316*delayed(mechanism(r, 1.21), .0213)
    wet += .119*delayed(mechanism(r, .84), .034)
    return wet


def burst(x, rate, duration=3., pitch_change=True):
    rng = random("variation")
    start = np.arange(0., duration, 1./rate)
    out = np.zeros(clock(duration+len(x)/SR*1.11))
    # Simultaneous physics events align to one 60 Hz tick.
    for t in start:
        i = clock(np.ceil(t*60.)/60.)
        shift = rng.uniform(.943, 1.045) if pitch_change else 1.
        sound = np.interp(np.arange(0., len(x), shift), np.arange(len(x)), x)
        out[i:i+len(sound)] += sound
    return out


def publish(name, body, rate, gain, energy):
    x = filtered(body, 37., 13900.)
    x[:9] *= ease(np.linspace(0., 1., 9))
    x[-clock(.025):] *= ease(np.linspace(1., 0., clock(.025)))
    previous = np.linalg.norm(x)/np.sqrt(SR)
    x *= db(energy) / previous
    # An isolated peak should not dictate the level of a whole firing sequence.
    limit = .734
    x = limit * np.tanh(x/limit)
    path = OUT/("v2_"+name+".wav")
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, SR, 0, "NONE", "NONE"))
        w.writeframes(np.rint(x*32767).astype("<i2").tobytes())
    with wave.open(str(path), "rb") as w:
        assert w.getnchannels() == 1 and w.getframerate() == SR
        y = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float)/32768.
    assert np.isfinite(y).all() and len(y)==len(x)
    le = 20*np.log10(np.linalg.norm(y)/np.sqrt(SR))
    print(f"{path.name}  {len(y)/SR:.3f}s  single-shot energy {le:.1f} dB FS·s")
    for factor in (1., 2., 3.):
        seq = burst(y, rate*factor) * db(gain-6.)
        level, tp = loudness(seq)
        print(f"  {factor:.0f}x {rate*factor:.1f}/s  {level:.2f} LUFS  {tp:.2f} dBTP")
        assert tp < -4.5, "insufficient simultaneous voice headroom"


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    publish("rifle", rifle(), 5.6, -6., -15.3)
    publish("shotgun", shotgun(), 2.65, -6., -12.1)
    publish("gatling", gatling(), 18.6, -8.5, -18.4)

