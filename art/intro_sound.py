"""Original Fog Harbor prologue, and the shared offline audio tools.

Run this file with Python, NumPy and imageio-ffmpeg. All waves, Foley,
instruments and room responses are synthesized locally. No samples required.
Times use the prologue's own first black frame as zero.
"""
from pathlib import Path
import json
import subprocess
import zlib

import imageio_ffmpeg
import numpy as np


OUT = Path(__file__).resolve().parents[1] / "godot" / "assets" / "audio"
SR = 48_000
TAU = 2. * np.pi
FF = imageio_ffmpeg.get_ffmpeg_exe()


def db(d):
    return 10. ** (d / 20.)


def rms(w):
    return np.sqrt(np.mean(w*w))


def unit(w):
    return w / max(1.e-9, rms(w))


def limit(x):
    return np.clip(x, 0., 1.)


def ease(x):
    x = limit(x)
    return x*x*(3. - 2.*x)


def clock(sec):
    return round(SR*sec)


def random(key):
    return np.random.default_rng(zlib.crc32(key.encode("utf8")))


def delayed(x, sec):
    n = clock(sec)
    out = np.zeros_like(x)
    if 0 <= n < len(x):
        out[n:] = x[:len(x)-n]
    return out


def spectral(hz, lo, hi):
    # A rounded passband. No hard Fourier edges or ringing near transients.
    return ((1. + (lo / np.maximum(hz, 1.))**6) * (1. + (hz/hi)**6))**-.5


def filtered(x, lo, hi):
    n = 1 << (len(x)+clock(.055)-1).bit_length()
    response = spectral(np.fft.rfftfreq(n, 1/SR), lo, hi)
    return np.fft.irfft(np.fft.rfft(x, n) * response, n)[:len(x)]


class Take:
    """Seed each independent cue by name so that edits preserve all other cues."""
    def __init__(self, key, seconds):
        self.d = seconds
        self.rng = random(key)
        self.t = np.arange(clock(seconds)) / SR

    def band(self, lo, hi):
        n = 1 << (len(self.t)-1).bit_length()
        shape = spectral(np.fft.rfftfreq(n, 1/SR), lo, hi)
        spectrum = self.rng.standard_normal((2, n//2 + 1))
        a = np.fft.irfft((spectrum[0]+1j*spectrum[1])*shape, n)
        return unit(a[:len(self.t)])

    def drift(self, rate):
        # Continuously moving random control with zero slope at its knots.
        x = self.t * rate
        k = x.astype(int)
        knots = self.rng.uniform(-1., 1., k[-1]+2)
        return knots[k] + (knots[k+1] - knots[k]) * ease(x-k)

    def sweep(self, *knots):
        times, values = zip(*knots)
        return np.interp(self.t, times, values)

    def cycles(self, hz):
        return hz*self.t if np.isscalar(hz) else np.cumsum(hz)/SR

    def sine(self, hz, phase=0.):
        return np.sin(TAU*self.cycles(hz) + phase)

    def tail(self, sec, attack=.0007):
        return np.exp(-self.t / sec) * ease(self.t / attack)

    def window(self, attack=.0015, release=.01):
        return ease(self.t/attack) * ease((self.d-self.t)/release)

    def modes(self, modes, ratio=1.):
        return sum(self.sine(hz*ratio, self.rng.uniform(-1., 1.))*amp*self.tail(sec)
                   for hz, amp, sec in modes)


def street_echo(seed, hall, side):
    """Synthetic impulse response of a narrow street or a reverberant score hall."""
    ir = Take(seed+"."+side, 2.75 if hall else 1.31)
    t = ir.t
    early = ir.rng.uniform(.024, .041) if hall else ir.rng.uniform(.012, .024)
    fade = ease((t-early) / (.059 if hall else .027))
    scale = 1. if hall else .46
    wash = (ir.band(100., 960.) * np.exp(-t/(scale*.418))
            + ir.band(810., 3370.) * np.exp(-t/(scale*.312)) * .79
            + ir.band(3000., 8990.) * np.exp(-t/(scale*.184)) * .47)
    wash *= fade
    wash /= np.linalg.norm(wash)
    # Sparse returns off the metal shop front, opposite facade and pavement.
    taps = np.zeros_like(t)
    for at, amp in [(.018, .65), (.044, -.44), (.071, .32), (.133, .26), (.206, -.21)]:
        n = clock((at + ir.rng.uniform(-.005, .005)) * (1.8 if hall else 1.))
        taps[n] = amp
    return wash + filtered(taps, 128., 5770.)


class Scene:
    def __init__(self, name, seconds):
        self.name = name
        self.seconds = seconds
        self.out = np.zeros((clock(seconds), 2))
        self.sends = [np.zeros(len(self.out)) for _ in range(2)]

    def cue(self, at, mono, level, pan=0., wet=.2, hall=0.):
        """Level at centre is per-channel dB RMS. Pan can be a moving trajectory."""
        start = clock(at)
        count = min(len(self.out)-start, len(mono))
        if count <= 0:
            return
        end = start + count
        voice = unit(mono[:count]) * db(level)
        # Keep sample edges silent while preserving submillisecond Foley attacks.
        n = min(count//2, 12)
        voice[:n] *= np.linspace(0., 1., n)
        k = min(count//2, 336)
        voice[-k:] *= np.linspace(1., 0., k)
        dest = self.out[start:end]
        pan = np.clip(pan if np.isscalar(pan) else pan[:count], -.97, .97)
        dest[:, 0] += voice*np.sqrt(1.-pan)
        dest[:, 1] += voice*np.sqrt(1.+pan)
        self.sends[0][start:end] += voice * wet
        self.sends[1][start:end] += voice * hall

    def render(self, fade_in=.038, fade_out=.334):
        out = self.out.copy()
        for b, send in enumerate(self.sends):
            if not np.any(send):
                continue
            for side in (0, 1):
                ir = street_echo(self.name+str(b), bool(b), str(side))
                n = 1 << (len(out)+len(ir)-1).bit_length()
                ret = np.fft.irfft(np.fft.rfft(ir, n)*np.fft.rfft(send, n), n)[:len(out)]
                # Calibrate each return to its send. This preserves stereo imaging
                # when the music and the sparse impact buses have different spectra.
                out[:, side] += unit(ret) * rms(send)
        for c in (0, 1):
            out[:, c] = filtered(out[:, c], 28., 15000.)
        in_n = clock(fade_in)
        out_n = clock(fade_out)
        out[:in_n] *= ease(np.linspace(0., 1., in_n))[:, None]
        out[-out_n:] *= ease(np.linspace(1., 0., out_n))[:, None]
        return out


def loudness(x):
    """Measure only. Do not run a gain rider over deliberately quiet passages."""
    channels = 1 if x.ndim == 1 else 2
    report = subprocess.run(
        [FF, "-nostdin", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(SR),
         "-ac", str(channels), "-i", "pipe:0", "-af", "loudnorm=print_format=json",
         "-f", "null", "-"], capture_output=True, input=x.astype("<f4").tobytes(),
        check=True).stderr
    stats = json.loads(report[report.rfind(b"{"):report.rfind(b"}")+1])
    return float(stats["input_i"]), float(stats["input_tp"])


def master(x, target=-20., ceiling=-3.25):
    integrated, peak = loudness(x)
    # Curved knee only above the last 6 dB. Avoid compressing the atmosphere.
    gain = target - integrated
    edge = db(ceiling)
    x = x * db(gain)
    if peak + gain > ceiling:
        knee = edge * .53
        x = np.sign(x) * np.where(abs(x) < knee, abs(x),
                                    knee + (edge-knee)*np.tanh((abs(x)-knee)/(edge-knee)))
    return x


def print_report(path, x):
    level, tp = loudness(x)
    assert np.isfinite(x).all() and tp < -.5
    print(f"{path.name}   {len(x)/SR:.3f} s   {level:.2f} LUFS   {tp:.2f} dBTP"
          f"   {path.stat().st_size//1024} KiB", flush=True)


def write_ogg(name, x, target=-20., quality=5):
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT/(name+".ogg")
    x = master(x, target)
    assert x.shape == (len(x), 2)
    subprocess.run(
        [FF, "-hide_banner", "-nostdin", "-loglevel", "error", "-y",
         "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "pipe:0",
         "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libvorbis",
         "-q:a", str(quality), str(dest)], check=True, input=x.astype("<f4").tobytes())
    decoded = subprocess.check_output(
        [FF, "-hide_banner", "-nostdin", "-loglevel", "error", "-i", str(dest),
         "-f", "f32le", "-ac", "2", "-ar", str(SR), "pipe:1"])
    test = np.frombuffer(decoded, "<f4").reshape((-1, 2))
    assert abs(len(x)-len(test)) <= 128
    print_report(dest, test)


def bowed(key, duration, base, rough=.65, attack=.5):
    """Section of low strings. Bow slip excites bridge and air resonances."""
    r = Take(key, duration)
    vibrato = (r.drift(4.)*.003 + .0033*r.sine(r.drift(1.)*.39+5.23)
               + .008*r.drift(1.3) + .0015*r.drift(148.))
    note = base*(1. + vibrato - .026*r.tail(.135, .014))
    phase = TAU*r.cycles(note)
    dry = np.zeros_like(r.t)
    # Slowly migrating nodes as bow pressure changes. Individual modes have
    # different start phases and slightly stretched upper partials.
    for k in range(1, 26):
        hz = k*base
        body = (1.1*np.exp(-((hz-195.)/64.)**2) + 1.7*np.exp(-((hz-347.)/100.)**2)
                + 1.7*np.exp(-((hz-732.)/141.)**2) + 1.2*np.exp(-((hz-1211.)/337.)**2))
        level = (.63 + rough*body) / k**1.02
        flutter = r.rng.uniform(.52, 1.75)
        dry += np.sin(phase*k*(1.+3.e-6*k*k) + r.rng.uniform(-2., 2.)) * (
            .75+.23*r.sine(flutter, r.rng.random()*TAU)) * level
    bow = r.band(140., 1470.) * .073 + r.band(1250., 5100.) * .044
    air = bow * (1.+np.cos(phase)*.35) * rough
    dry = np.tanh(1.42*dry) + air
    return dry * (.79+.21*r.drift(2.1)) * r.window(attack, min(duration*.46, 1.45))


def bell(key, duration, root):
    # Low bronze warning bells share the port's tonal centre without a melody.
    r = Take(key, duration)
    w = r.modes([(root, .39, 1.73), (root*2.008, .37, 1.22),
                 (root*2.388, .31, .94), (root*3.172, .205, .81),
                 (root*4.03, .143, .79), (root*5.86, .078, .69),
                 (root*8.089, .03, .42)])
    return w*r.window(.015, .59) + r.band(330., 2830.)*.09*r.tail(.025, .005)


def bass_attack(key, duration, f):
    """Low electric strings against the slower, bowed pedal."""
    r = Take(key, duration)
    bend = .019*r.tail(.145) + .005*r.sine(4.3) + .004*r.drift(3.)
    phase = TAU*r.cycles(f*(1.+bend))
    pick = r.band(578., 2800.) * .27 * r.tail(.032)
    note = np.zeros_like(phase)
    for k in range(1, 20):
        weight = np.sin(k*np.pi*.19) * (1.+.57*np.cos(k*.87)) / k**.91
        note += weight*np.sin(phase*k*(1.+.000011*k*k))*r.tail(1.78/(1.+k*.094), .009)
    amp = np.tanh((note + pick)*3.19)
    cab = .54*filtered(amp, 77., 1060.) + .66*filtered(amp, 207., 684.)
    return cab*r.window(.007, .48)


def score(s):
    # Original statement of the harbor's E pedal. The second entrance
    # inverts the first, leaving a vacuum when the last walkers disappear.
    for n, (at, duration, f, level) in enumerate([
        (.63, 4.29, 41.203, -33.4), (3.06, 3.98, 61.735, -35.7),
        (5.64, 4.58, 49.000, -32.8), (8.20, 3.99, 43.654, -33.2),
        (10.74, 4.37, 41.203, -31.0), (13.48, 4.11, 61.735, -34.3),
        (16.04, 3.43, 55., -36.3), (18.41, 2.78, 43.654, -37.6),
        (24.28, 3.92, 41.203, -36.), (26.41, 3.68, 61.735, -34.9),
        (28.31, 2.49, 41.203, -32.3),
    ]):
        tone = bowed("bass"+str(n), duration, f, .81)
        other = bowed("cello"+str(n), duration, f*2.003, .97, .73)
        s.cue(at, tone, level, -.115 if n % 2 else .126, 0., .41)
        s.cue(at, other, level-4.7, .225 if n % 2 else -.26, 0., .52)
        if n != 7:
            attack = bass_attack("pick"+str(n), 2.48, f)
            s.cue(1.29 if n==0 else at+.16, attack, level-1.7, .037, 0., .31)
    # Fragile upper harmonics under the descent past the upper windows.
    for n, (at, duration, f, level) in enumerate([
        (1.63, 5.28, 164.81, -40.1), (5.99, 4.48, 246.94, -41.4),
        (8.21, 3.18, 220., -42.3), (10.39, 4.36, 207.65, -40.6),
        (13.69, 4.62, 196., -43.2), (23.21, 4.17, 123.47, -44.),
        (26.26, 4.48, 164.81, -40.),
    ]):
        lead = bowed("viola"+str(n), duration, f, .28, 1.31)
        s.cue(at, lead, level, -.27 if n%2 else .31, 0., .71)
    for i, when in enumerate([1.34, 11.92, 26.94]):
        s.cue(when, bell("bell"+str(i), 3.8, 82.41), -42.+i*.8, .12, .09, .56)
    for at, level, tail in [(1.28, -33., .59), (6.95, -37., .51), (11.82, -31.8, .63),
                            (14.29, -37., .38), (26.88, -34., .53), (30.29, -29.1, .33)]:
        r = Take("pedal"+str(at), 1.57)
        hit = r.sine(41.2+83.*r.tail(.057, .027))
        hit += .34*r.sine(82.4+103.*r.tail(.031, .014)) + .22*r.band(60., 291.)
        s.cue(at, np.tanh(hit)*r.tail(tail, .042), level, 0., .065, .15)
    # Swell into the painted sign, then let the street take over.
    for at, duration, level in [(10.02, 1.94, -36.7), (22.61, 1.02, -41.2),
                                (29.49, .96, -37.1)]:
        r = Take("rise"+str(at), duration)
        wind = r.band(86., 333.) + .59*r.band(290., 1470.) + .23*r.band(1729., 4238.)
        glass = r.sine(132.+r.t**2 * 11.) + .7*r.sine(219.+r.t**2*31.)
        s.cue(at, (wind+.32*glass)*r.window(duration-.073, .085), level,
              r.sweep((0., -.43), (duration, .28)), .13, .25)


def weather(s):
    # Three independent layers from the distant quay down to the nearest drops.
    for n in range(2):
        r = Take("rain"+str(n), s.seconds)
        side = (-1., 1.)[n]
        swells = r.sweep((.1, .68), (4., 1.), (8., .85), (11., 1.08),
                         (14., .67), (21., .81), (23.6, .68), (27., .49), (30., .74))
        wind = (.64*r.band(52., 243.) + .52*r.band(174., 721.) + .17*r.band(605., 1950.))
        veil = r.band(1450., 7180.) + .48*r.band(5090., 11320.)
        s.cue(0., wind*swells*(1.+r.drift(.74)*.3), -42.8, side*.72, 0.)
        s.cue(0., veil*swells*(1.+r.drift(1.64)*.17), -52.5, side*.91, 0.)
    r = Take("thunder", 6.91)
    rolls = 1.+.61*r.drift(4.3)+.28*r.drift(18.)
    thunder = (r.band(34., 102.) + .67*r.band(95., 251.) + .14*r.band(224., 530.))
    thunder *= rolls*r.window(.48, 4.17)
    s.cue(.05, np.tanh(thunder), -31.2, r.sweep((0., -.31), (6.91, .57)), .07, .24)
    r = Take("coast", 8.3)
    horn = r.sine(116.+r.drift(1.48)*1.1) + .48*r.sine(172.+r.drift(.9)*.77)
    s.cue(.32, horn*r.window(2.32, 4.56), -40.5, -.63, .10, .61)
    q = random("drizzle")
    for j in range(234):
        at = q.uniform(.05, s.seconds-.12)
        r = Take("drip"+str(j), .086)
        f = q.uniform(802, 4810)
        ring = r.sine(f*(1.+r.t*q.uniform(1.9, 8.)))
        tick = .56*ring + .87*r.band(714., 5610.)
        s.cue(at, tick*r.tail(q.uniform(.0035, .015), .00029),
              q.uniform(-63., -47.), q.uniform(-.91, .91), .18)
    for n, at in enumerate([2.93, 4.22, 6.55, 8.67, 10.11, 10.26, 13.49, 15.01,
                            18.63, 21.03, 21.18, 22.49, 25.41, 28.31, 29.47]):
        r = Take("gutter"+str(n), .232)
        f = r.rng.uniform(415., 862.)
        plip = r.sine(f*(1.+99.*r.t**1.45)) * r.tail(.024, .003)
        plip += .63*r.band(297., 2638.)*r.tail(.034, .008)
        s.cue(at, plip, q.uniform(-49., -44.), q.uniform(-.87, .92), .27)


def fire(s, key, at, duration, pan, level):
    r = Take(key, duration)
    env = r.window(min(1.18, duration*.36), min(.86, duration*.34))
    roast = r.band(69., 217.)*.41 + r.band(219., 811.)*.73 + r.band(1282., 3933.)*.39
    roast *= (1.+.44*r.drift(7.)+.33*r.drift(22.))*env
    s.cue(at, roast, level, pan, .14)
    for i in range(round(duration*16.)):
        t = r.rng.uniform(.025, duration-.12)
        gain = env[clock(t)]
        if gain <= .15:
            continue
        p = Take(key+"."+str(i), .078)
        tone = p.rng.uniform(180., 410.)
        snap = p.sine(tone+178.*p.tail(.007, .0009)) + .64*p.band(410., 3440.)
        snap = snap*p.tail(p.rng.uniform(.0029, .018)) + p.band(2020., 8747.)*p.tail(.009)
        s.cue(at+t, snap, level+r.rng.uniform(-18., .6)+20*np.log10(gain),
              np.clip(pan+r.rng.uniform(-.12, .12), -.93, .93), .13)


def throat(key, length, pitch_curve, throat_scale=1., strain=.55):
    """Rough glottal pulses, subharmonic breaks, mouth formants and breath."""
    r = Take(key, length)
    hz = r.sweep(*pitch_curve) * (1.+strain*(.12*r.drift(22.)+.073*r.drift(116.)))
    phase = r.cycles(hz)
    # A punctuated glottal opening followed by an asymmetric noisy closure.
    cycle = phase % 1.
    pulses = np.exp(-13.*cycle) - .31*np.exp(-4.1*cycle)
    pulses *= (1.+.4*np.sin(phase*np.pi)+.17*np.sin(phase*TAU/3.))
    pulses *= (.98+.49*r.drift(63.))
    breath = (.23*r.band(102., 768.)+.13*r.band(781., 3598.)) * (.32+.63*strain)
    excite = pulses + breath*(.48+.51*ease(cycle))
    # Mouth opens on the louder middle of the call, then narrows again.
    mouth = r.window(length*.44, length*.37)
    dry = filtered(excite, 59., 3640.*throat_scale)
    def vowel(bands):
        return sum(filtered(excite, lo*throat_scale, hi*throat_scale)*amp
                   for lo, hi, amp in bands)
    open_ = vowel([(291., 565., 1.3), (754., 1174., .63), (1424., 2381., .51)])
    closed = vowel([(100., 253., 1.49), (431., 768., .78), (1183., 1633., .23)])
    voice = (.41*dry + mouth*open_ + (1.-mouth)*closed)
    tremble = 1.+strain*(.47*r.drift(18.)+.38*r.drift(36.)+.23*r.sine(9.+r.drift(2.)*3.))
    y = np.tanh(voice*(2.6+strain*.81)) * tremble + breath*.41
    return filtered(y, 45., min(7300., 4300.*throat_scale))*r.window(.041, length*.19)


def rooftop(s):
    r = Take("transformer", 6.43)
    ballast = r.sine(119.8+.61*r.drift(.76)) + .62*r.sine(239.6+.19*r.drift(.62))
    ballast += r.band(186., 790.)*.4 + .21*r.band(821., 3446.)
    hum = ballast * (.74+.17*r.drift(34.)+.16*r.drift(3.))
    s.cue(1.02, hum*r.window(.48, 1.2), -46.1, -.15, .07)
    for i, at in enumerate([1.23, 1.31, 4.18, 5.97, 11.84, 12.04]):
        p = Take("contact"+str(i), .14)
        dart = p.band(990., 8841.) + .44*p.sine(1503.)
        s.cue(at, dart*p.tail(.013), -46.+(2. if i==0 else 0.), .34, .22)
    # The crow takes flight on the downbeat, then passes toward the left.
    for i, at in enumerate([5.37, 5.99]):
        p = Take("raven"+str(i), .44)
        freq = p.sweep((0., 613.), (.065, 872.), (.17, 773.), (.305, 704.), (.44, 447.))
        phase = TAU*p.cycles(freq*(1.+.019*p.drift(63.)+.071*p.sine(17.)))
        call = (np.sin(phase) + .56*np.sin(phase*2.+.65) + .33*np.sin(phase*3.)
                + .31*np.sin(phase*.5) + .29*p.band(411., 1847.))
        call *= (.72+.24*p.sine(32.)+.18*p.drift(70.))*p.window(.058, .211)
        s.cue(at, call, -31.5-i*2.8, .42-.64*i, .21, .27)
    for i, at in enumerate([5.71, 5.93, 6.16, 6.41, 6.73, 7.04, 7.39]):
        p = Take("flap"+str(i), .255)
        flap = p.band(76., 281.) + .89*p.band(227., 1028.) + .59*p.band(1534., 5210.)
        beats = p.tail(.038, .046) + delayed(.39*p.tail(.049, .018), .098)
        s.cue(at, flap*beats, -35.7-2.71*i, max(-.86, .37-.31*i), .27)
    fire(s, "window", 8.69, 2.95, -.51, -40.2)
    fire(s, "bin", 14.19, 16.61, -.81, -41.4)


def step(s, key, at, pan, level, surface="wet", heavy=False):
    r = Take(key, .347 if heavy else .279)
    scale = r.rng.uniform(.87, 1.14) * (.82 if heavy else 1.)
    shoe = r.band(70., 263.) + .57*r.sine((94.+108.*r.tail(.026))*scale)
    heel = shoe*r.tail(.043, .003)
    sole = delayed(r.band(102., 348.)*r.tail(.028, .006), .066)
    touch = r.band(748., 3291.)*r.tail(.024, .003)
    body = heel+.51*sole+.24*touch
    if surface == "wet":
        body += (r.band(371., 1926.)*.29+r.band(1819., 6386.)*.19)*r.tail(.066, .029)
        for _ in range(13):
            f = r.rng.uniform(631., 2198.)
            bead = r.sine(f*(1.+r.t*8.8))*r.tail(.012)
            body += delayed(bead, r.rng.uniform(.01, .169))*r.rng.uniform(.041, .164)
    elif surface == "steel":
        body += r.modes([(173., .49, .116), (338., .44, .08), (517., .23, .067),
                         (896., .113, .053), (1663., .09, .023)], scale)
    else:
        body += .24*(r.sine(717.*scale)+.67*r.band(583., 2935.))*r.tail(.018)
        body += delayed(body, .047)*.15
    s.cue(at, np.tanh(body*1.41), level, pan, .18 if surface == "wet" else .24)


def cloth(s, key, at, pan, level, duration=.34):
    r = Take(key, duration)
    swish = (r.band(137., 663.)*.36+r.band(563., 1421.)*.58+r.band(1235., 5759.)*.48)
    swish *= (1.+r.drift(46.)*.36+r.drift(12.)*.32)*r.window(duration*.47, duration*.51)
    s.cue(at, swish, level, pan, .12)


def procession(s):
    # Gaits travel independently. Keep the last 2.6 s before the lock empty.
    for i, (start, stride, steps, level, heavy) in enumerate([
        (14.49, .413, 8, -38., False), (14.70, .557, 7, -34.8, True),
        (15.18, .44, 8, -38.2, False), (15.45, .49, 8, -33.4, True),
        (16.24, .578, 7, -35.4, False), (16.96, .485, 8, -37., True),
    ]):
        rng = random("cadence"+str(i))
        for j in range(steps):
            at = start + j*stride + rng.uniform(-.054, .054) + .048*(j % 2)
            pos = 2.*j/(steps-1)-1.
            side = pos*.84
            gain = level - pos*pos*5.8 + rng.uniform(-1.51, 1.84) - 3.1
            key = f"shoes{i}.{j}"
            step(s, key, at, side, gain, heavy=heavy)
            if j % 3 == 1 or heavy:
                cloth(s, "drag"+key, at+.079, side, gain-6., .251)
    for i, (at, d, start, end, pitch, size, level) in enumerate([
        (14.63, 1.47, -.78, -.21, 98., .84, -35.8),
        (15.36, .97, -.29, .34, 161., 1.26, -33.4),
        (15.72, 2.48, -.53, .71, 54., .86, -29.9),
        (16.86, 1.20, .05, .68, 127., 1.13, -36.4),
        (17.46, 1.82, -.62, .37, 92., .74, -32.8),
        (18.37, 1.11, .17, .86, 161., 1.07, -37.),
        (19.06, 1.61, .14, .84, 66., .86, -35.4),
    ]):
        key = "throat"+str(i)
        r = Take(key, d)
        groan = throat(key, d, [(0., pitch*.76), (.33*d, pitch*1.31),
                               (.83*d, pitch*.96), (d, pitch*.66)], size, .9)
        shape = r.sweep((0., .17), (.31*d, 1.), (.49*d, .46), (.72*d, .79), (d, .1))
        s.cue(at, groan*shape, level+1.4, r.sweep((0., start), (d, end)), .22, .08)


def metal(s, key, at, pan, level, ratio=1., scale=1.):
    """Latch and slat impacts share the fundamental of the iron frame."""
    r = Take(key, .59*scale)
    plate = r.modes([(110., .58, .149*scale), (174., .63, .17*scale),
                     (307., .41, .125*scale), (468., .37, .089*scale),
                     (771., .32, .074*scale), (1032., .18, .107*scale),
                     (1641., .17, .061*scale), (3201., .1, .048*scale)], ratio)
    strike = r.band(167., 2382.)*r.tail(.026*scale)
    bite = r.band(1822., 8013.)*r.tail(.01*scale)
    s.cue(at, np.tanh(plate*.75+strike+.77*bite), level, pan, .29)


def shutter(s):
    metal(s, "deadbolt", 23.65, .12, -26.9, 1.54, .73)
    metal(s, "spring", 23.72, -.03, -32.1, 1.96, .53)
    metal(s, "slide", 23.817, -.06, -24.4, .82, 1.24)
    r = Take("rollers", 2.93)
    speed = r.sweep((0., .13), (.13, .67), (.39, .87), (1.19, .99),
                    (1.47, .87), (1.88, .96), (2.41, 1.), (2.78, .83), (2.93, .15))
    speed *= 1.+r.drift(6.)*.052
    spacing = r.cycles(12.1*speed)
    motor = .37*r.sine(93.*speed) + .22*r.sine(262.*speed) + .12*r.sine(418.*speed)
    rub = r.band(114., 502.)*.66 + r.band(585., 2220.)*.37 + r.band(2004., 6075.)*.11
    chatter = ((1.+np.cos(TAU*spacing))*.5)**4
    grind = (rub*(.77+chatter*.76)+motor) * speed
    s.cue(23.806, grind*r.window(.072, .145), -29.2, 0., .24)
    # Hinges pivoting around the drum, irregular returns from left and right rails.
    for i in range(1, int(spacing[-1])+1):
        at = 23.806 + np.searchsorted(spacing, i)/SR
        metal(s, "slat"+str(i), at, r.rng.uniform(-.29, .29), r.rng.uniform(-45., -37.),
              r.rng.uniform(1.06, 1.26), r.rng.uniform(.35, .51))
    for j, (at, d, pan, f) in enumerate([(23.94, .66, -.36, 763.), (24.73, .6, .4, 485.),
                                          (25.89, .73, .29, 572.)]):
        p = Take("hinge"+str(j), d)
        hz = f*(1.+.19*p.drift(10.)+.022*p.drift(213.)+.035*p.sine(14.))
        squeak = .59*p.sine(hz)+.14*p.sine(2.38*hz)+.46*p.band(f*.72, f*1.7)
        squeak *= (.56+.42*p.drift(17.))*p.window(.14, .22)
        s.cue(at, squeak, -37., pan, .24)
    for i, at in enumerate([23.88, 26.79]):
        p = Take("brake"+str(i), .435)
        freq = p.sweep((0., 1274.), (.026, 1369.), (.138, 1338.), (.221, 1229.), (.435, 1174.))
        phase = TAU*p.cycles(freq*(1.+.011*p.drift(51.)+.015*p.drift(373.)))
        stop = np.sin(phase) + .67*np.sin(phase*1.656) + .82*p.band(1206., 5127.)
        stop += p.band(434., 2699.) * .63
        stop *= (.78+.47*p.drift(51.))*p.window(.021, .284)
        s.cue(at, stop, -29.9, .14 if i else -.16, .31)
    metal(s, "stop", 26.693, .04, -23.1, .83, 1.58)
    metal(s, "jounce", 26.765, -.27, -28.4, 1.12, .91)
    metal(s, "seat", 26.921, .22, -32.3, 1.23, .75)
    for i, (at, pan, level) in enumerate([(26.92, .11, -35.7), (27.34, -.05, -32.3),
                                           (27.87, .078, -30.5), (28.38, -.094, -30.9),
                                           (28.92, .069, -33.5)]):
        step(s, "ranger"+str(i), at, pan, level, "tile" if i<2 else "wet", True)
        cloth(s, "rangerCoat"+str(i), at-.13, pan, level-7.4)
    cloth(s, "draw", 29.49, -.14, -33.9, .58)
    cloth(s, "holster", 29.77, .04, -38., .37)
    metal(s, "lock", 29.812, -.073, -30.8, 2.18, .49)
    metal(s, "check", 29.938, .036, -31.6, 2.64, .34)
    metal(s, "trigger", 30.023, -.07, -37., 2.03, .21)


def arrival():
    s = Scene("arrival", 30.80)
    score(s)
    weather(s)
    rooftop(s)
    procession(s)
    shutter(s)
    return s.render(.28, .38)


if __name__ == "__main__":
    write_ogg("arrival", arrival(), -20.5)

