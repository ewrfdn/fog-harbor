"""Fog Harbour's original score and effects. No samples or external media.
Run in desktop Python with NumPy and imageio-ffmpeg. Source time is in seconds.
The audio files are all 24 kHz mono. Both engines position landmarks in stereo.
"""
from pathlib import Path
import subprocess
import wave
import zlib
import imageio_ffmpeg
import numpy as np

DEST = Path(__file__).resolve().parents[1] / "godot" / "assets" / "audio"
RATE = 24_000
TAU = 2 * np.pi


class Sound:
    def __init__(self, name, length):
        self.name = name
        self.t = np.arange(round(RATE * length)) / RATE
        # A change to the timing of one cue should not redraw any other sound.
        self.rng = np.random.default_rng(zlib.crc32(name.encode("ascii")))

    def sine(self, hz, phase=0.):
        angle = hz*self.t if np.isscalar(hz) else np.cumsum(hz)/RATE
        return np.sin(TAU*angle + phase)

    def decay(self, seconds, attack=.001):
        return np.exp(-self.t/seconds) * np.minimum(self.t/attack, 1.)

    def band(self, lo, hi):
        # Band-limited noise with a soft roll-off at both ends.
        freq = np.fft.rfftfreq(len(self.t), 1/RATE)
        spectrum = np.fft.rfft(self.rng.standard_normal(len(self.t)))
        mask = np.minimum((freq-lo)/max(1, lo*.31), (hi-freq)/max(1, hi*.23))
        a = np.fft.irfft(spectrum*np.clip(mask, 0, 1), n=len(self.t))
        return a / max(1.e-7, a.std())

    def save(self, sound, energy, limit=.79, loop_fade=0.):
        """Normalise effects by event energy and loops by mean level, then cap peaks."""
        x = sound.copy()
        if loop_fade:
            # Preserve the transition into the final extra half-second at the
            # loop point. The two windows sum to unity in power.
            n = round(RATE*loop_fade)
            angle = np.linspace(0., TAU*.25, n)
            x[:n] = x[:n]*np.sin(angle) + x[-n:]*np.cos(angle)
            x = x[:-n]
        else:
            x *= np.minimum(self.t/.0006, 1.)
            x *= np.clip((self.t[-1]-self.t)/.019, 0., 1.)
        ref = np.sqrt(np.mean(x*x) if loop_fade else np.sum(x*x)/RATE)
        assert ref > 1.e-9 and np.isfinite(x).all()
        x *= min(limit / np.max(abs(x)), 10**(energy/20) / ref)
        payload = np.rint(x*32767).astype("<i2").tobytes()
        if loop_fade:
            subprocess.run([
                imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-y", "-hide_banner", "-v", "error",
                "-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", "pipe:0",
                "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libvorbis",
                "-q:a", "4", str(DEST / (self.name+".ogg")),
            ], input=payload, check=True)
        else:
            with wave.open(str(DEST / (self.name+".wav")), "wb") as stream:
                stream.setparams((1, 2, RATE, 0, "NONE", "NONE"))
                stream.writeframes(payload)


def delay(x, seconds):
    n = round(RATE*seconds)
    return np.pad(x[:len(x)-n], (n, 0))


def echoes(x, *taps):
    return x + sum(delay(x, lag)*amp for lag, amp in taps)


def fire():
    # Short, mid-forward rifle report, receiver snap and two alley returns.
    r = Sound("rifle", .61)
    spark = r.band(2100, 7600)*r.decay(.009)
    burst = r.band(245, 2040)*r.decay(.031) + r.band(68, 330)*r.decay(.06)
    blow = r.sine(81 + 290*r.decay(.018))*r.decay(.069)
    bang = np.tanh(spark*.77 + burst*.84 + blow*1.04)
    action = (r.sine(1441)+r.band(610, 5960)) * r.decay(.011)
    body = echoes(bang, (.047, .185), (.139, .11), (.215, .036))
    body += .142*delay(action, .068) + .056*delay(action, .095)
    r.save(body, -17.25)

    # Rotary has a shallow, high mechanical chatter and a closing locking tooth.
    r = Sound("gatling", .237)
    metal = r.sine(707+397*r.decay(.009))*.42 + r.sine(1544)*.22
    thump = r.band(134, 374)*r.decay(.021)
    ratchet = (metal+r.band(1200, 5740)*.5)*r.decay(.022)
    air = r.band(502, 2746)*r.decay(.017)
    bang = np.tanh(.8*ratchet + .75*air + 1.5*thump)
    body = echoes(bang, (.038, .132), (.087, .082))
    body += delay((r.sine(518)+r.sine(388))*.062*r.decay(.018), .026)
    r.save(body, -20.65, .71)

    # Slower shotgun blast, two out-of-phase pressure bands and a pump slide.
    r = Sound("shotgun", .94)
    air = r.band(93, 579)*r.decay(.105) + r.band(340, 1830)*r.decay(.052)
    snap = r.band(1240, 4880)*r.decay(.014)
    blow = r.sine(51+92*r.decay(.025))*r.decay(.139) + r.band(48, 119)*r.decay(.128)
    bang = np.tanh(.83*snap+.75*air+blow)
    slide = r.band(395, 3618)*r.decay(.039, .024)
    clack = (r.band(1090, 6274)+.94*r.sine(687))*r.decay(.013)
    body = echoes(bang, (.067, .254), (.143, .153), (.254, .071), (.354, .038))
    body += .15*delay(slide, .147) + .176*delay(clack, .201) + .21*delay(clack, .267)
    r.save(body, -14.65, .85)


def feet():
    # Two contacts per footfall. Surface noise comes between the heel and toe.
    for name, length, energy in [("step", .32, -22.), ("splash", .391, -21.6),
                                  ("tile", .38, -22.3), ("deck", .498, -22.3)]:
        r = Sound(name, length)
        heel = (.75*r.band(64, 230)+.55*r.sine(94+90*r.decay(.018)))*r.decay(.043, .004)
        toe = delay(r.band(81, 313)*r.decay(.031, .006), .068)
        sole = r.band(655, 3031)*r.decay(.016)
        foot = heel + toe*.467 + sole*.34
        if name in ("step", "splash"):
            # A thin sheet of displaced rain, then individual droplets.
            wet = name == "splash"
            grit = r.band(1283, 6488)*r.decay(.048, .016)
            spray = r.band(382, 2722)*r.decay(.069, .027)
            foot += grit*(.26 if wet else .165)+spray*(.35 if wet else .092)
            for _ in range(12 if wet else 5):
                start = r.rng.uniform(.016, .19 if wet else .12)
                pitch = r.rng.uniform(458, 2141)
                bead = r.sine(pitch + r.t*pitch*7.)*r.decay(r.rng.uniform(.006, .018))
                foot += delay(bead, start)*r.rng.uniform(.08, .183)
        elif name == "tile":
            tap = (r.sine(735)+r.band(769, 2319)*.58)*r.decay(.019)
            foot = echoes(foot+.32*tap, (.029, .34), (.057, .16), (.107, .063))
        else:
            plate = (r.sine(174)*.56 + r.sine(369)*.42 + r.sine(816)*.14)*r.decay(.085)
            foot += plate + delay(.39*plate, .072)
        r.save(np.tanh(foot*1.6), energy, .75)


def local_cues():
    # The triage counter's ageing two-tone PA relay.
    r = Sound("triage", 2.01)
    speaker = r.band(385, 3283)
    chime = np.zeros_like(r.t)
    for dt, hz in [(.137, 642), (.412, 856), (.823, 642)]:
        pitch = hz + 2.3*r.sine(4.31)
        chime += delay((r.sine(pitch)+.111*r.sine(2*pitch))*r.decay(.227, .019), dt)
    relay = speaker*r.decay(.019)
    chime += .113*relay+.081*delay(relay, 1.49)
    chime += .022*speaker*np.minimum(1, r.t*22)*r.decay(.893, .009)
    r.save(echoes(chime, (.079, .187), (.163, .097)), -12.9, .63)

    # Bronze modes are inharmonic. A second strike rattles the clapper.
    r = Sound("tower", 3.82)
    strike = r.band(486, 2250)*r.decay(.018)*.19
    for f, amp, tail in [(101,.55,1.63),(201,.84,1.13),(239,.39,.99),(305,.54,.67),
                         (408,.39,.73),(514,.29,.59),(688,.14,.301),(816,.17,.487)]:
        strike += amp*(r.sine(f)+.56*r.sine(f+1.27))*r.decay(tail, .012)
    r.save(echoes(strike, (.154, .277), (.279, .118), (.493, .078)), -11.6, .64)

    # Brake squeal bleeds into a pair of passing bogies over the rail joints.
    r = Sound("platform", 2.93)
    speed = 1.08 - r.t*.073 + .015*r.sine(6.45)
    transfer = (r.sine(803*speed)+.34*r.sine(1247*speed))*r.decay(.892,.47)
    clank = (r.band(99, 434)*.58+r.sine(167)*.41+r.sine(716)*.11)*r.decay(.078)
    wheels = r.band(54, 306)*r.decay(1.14, .314)
    for dt in [.2,.342,.659,.807,1.58,1.749,2.101,2.276]:
        wheels += delay(clank, dt)*1.29
    r.save(echoes(np.tanh(wheels+.312*transfer), (.113,.191), (.257,.088)), -12.4, .57)


    # Hanging bottles at the market rattle in the gusts.
    r = Sound("market", 2.19)
    wind = r.band(218, 719)*r.decay(.684, .197)*.24
    for dt, freq in [(.094, 1173),(.282, 1502),(.42, 996),(.948, 1494),(1.047, 1175),(1.22,754)]:
        body = (r.sine(freq)+r.sine(freq*1.003)*.51+r.sine(freq*2.161)*.29)*r.decay(.218,.002)
        glass = r.band(1200, 4480)*r.decay(.014)*.32
        wind += delay(body+glass, dt)*r.rng.uniform(.33,.65)
    r.save(echoes(wind, (.043,.22), (.174,.112)), -14.1, .60)

    # Damaged sound-on-film strip with capstan flutter and a broken reel.
    r = Sound("reel", 2.44)
    drive = 1.+.003*r.sine(21)+.013*r.sine(3.8)-.049*r.t
    chord = (r.sine(drive*164.81)+r.sine(drive*196.)*.62+r.sine(drive*246.94)*.59)
    motor = (r.band(110, 468)*.2 + r.band(705, 3456)*.066)*r.decay(1.61,.087)
    tick = r.band(345, 2130)*r.decay(.006)
    for n in range(37):
        motor += delay(tick, n*.047+(n/37.)**2*.176)*(.11 if n%4 else .26)
    reel = motor + .49*chord*r.decay(1.03,.52)*np.clip(1.38-r.t*.58,0,1)
    r.save(echoes(reel, (.072,.31), (.154,.148)), -12.5, .63)

    # Quay signal with audible upper partials on small phone speakers.
    r = Sound("ferry", 3.33)
    horn = .039*r.band(89, 413)
    for f, amp in [(89.,.59),(111.75,.57),(179.23,.24),(222.68,.23),(267.6,.41),(335.14,.27),(446.,.079)]:
        horn += amp*r.sine(f*(1.+.0024*r.sine(2.09)) - 5*r.decay(.126))
    body = np.tanh(horn)*np.minimum(1,r.t*4.4)*np.clip((1.92-r.t)/.308,0,1)
    r.save(echoes(body, (.232,.293), (.535,.199), (.891,.091), (1.198,.039)), -11.79, .55)

    # Near drops ring on the floor below a leaking roof.
    r = Sound("leak", .913)
    f = 510 + 496*r.t*9.6
    drop = (r.sine(f)+.46*r.sine(f*2.06))*r.decay(.042,.004)
    drop += .42*r.band(1317, 4281)*r.decay(.012)
    r.save(echoes(drop, (.043,.41), (.11,.169), (.326,.346), (.382,.159)), -20.7, .61)


def one_shots():
    r = Sound("impact", .283)
    w = r.band(83,368)*r.decay(.054)+r.band(806,3740)*r.decay(.038)*.59
    r.save(w+delay(r.band(1220,5200)*r.decay(.023),.036)*.65,-23.)
    r = Sound("hurt", .52)
    r.save(np.tanh((r.band(60,214)+r.sine(49+119*r.decay(.09)))*r.decay(.103)), -15.6)
    r = Sound("tap", .239)
    r.save(r.band(450,3320)*r.decay(.012)+.5*r.sine(933)*r.decay(.041)+.27*r.sine(468)*r.decay(.075), -28.)
    r = Sound("shard", .34)
    r.save((r.sine(1046)+r.sine(1556)*.33)*r.decay(.057), -22.)
    for j in range(3):
        r = Sound("howl"+str(j), 1.34)
        f = 77+j*12+r.sine(2.23)*8+37*r.decay(.19)-20*r.t
        throat = sum(r.sine(f*i+r.sine(.93+i)*3)**3/i**.6 for i in range(1,9))*.47
        breath = r.band(99,490)*.61+r.band(584,1149)*.29
        w = np.tanh(throat+breath*.67)*np.sin(np.pi*r.t/1.34)**.69*(.81+r.sine(17)*.12)
        r.save(w, -11.,.75)
    r = Sound("alarm",1.34)
    w = r.sine(534+88*r.sine(1.4))*np.clip(r.sine(1.56)*8,0,1)*r.decay(.71)+r.sine(63)*r.decay(.66)
    r.save(echoes(w, (.086,.26)), -13.8)
    for name, seq in [("gear",[438,660,878,1320]),("rank",[220,440,554,659,880]),
                      ("pack",[494,740]),("win",[220,329,440,554,659,989]),("fail",[247,196,146,123])]:
        step = .18 if name in ("win","fail") else .088
        r = Sound(name, (len(seq)-1)*step+1.684)
        w = 0.
        for i,f in enumerate(seq):
            tone = (r.sine(f)+r.sine(f*2.001)*.23+r.sine(f*.5)*.43)*r.decay(.247)
            tone += .22*r.band(800,5500)*r.decay(.028)
            w += delay(tone,step*i)
        r.save(echoes(w, (.23,.24)), -13.3 if name in ("win","fail") else -15.7)


def ambience():
    # One-second overlap on each loop. The browser can defer decoding
    # the defence stem until the player is nearing the end of the search.
    r = Sound("rain",21)
    rain = r.band(860,9400)*.205+r.band(141,931)*.16+r.band(41,140)*.17
    rain *= .81+.16*r.sine(1/8)+.08*r.sine(5/24)
    for _ in range(1260):
        k = r.rng.integers(0,len(r.t)-1801)
        u = r.t[:1800]
        rain[k:k+1800] += np.sin(TAU*u*r.rng.uniform(380,1900))*np.exp(-u*r.rng.uniform(52,186))*r.rng.uniform(.046,.32)
    r.save(rain, -16.4, .76, 1.)
    r = Sound("port",33)
    drone = r.sine(41.2)*.54+r.sine(61.8)*.19+r.sine(82.45)*.16+r.sine(123.675)*.096+r.band(53,112)*.104
    drone *= .56+.31*r.sine(.05)+.09*r.sine(.2)
    for when,f in [(4,92),(8,77),(19,73),(26,92)]:
        w = (r.sine(f)+.28*r.sine(f*2+.2)+.16*r.sine(f*3)+r.sine(f*.5)*.56)*r.decay(2.5,1/.66)
        drone += delay(w,when)
    siren = (r.sine(511+112*r.sine(.3))+r.sine(513+108*r.sine(.3)))*.079
    r.save(drone+siren*(.5+.5*r.sine(.05)), -16.9,.78,1.)
    r = Sound("pulse",33)
    pulse = (r.sine(48.5)+.24*r.sine(97.125))*(.62+.38*r.sine(.125))*.47
    for i in range(48):
        w = r.sine(52+43*r.decay(.03))*r.decay(.115)+.36*r.band(84,316)*r.decay(.046)
        pulse += delay(w,i*2/3)*.7 + delay(w,i*2/3+.219)*.32
    for i,f in enumerate([146.83,138.59,110.,98.,146.83,164.81,110.,103.83]):
        pulse += delay((r.sine(f)+r.sine(1.005*f)+r.sine(f*1.5)*.22)*r.decay(1.68,1/.9),i*4)*.4
    r.save(pulse, -17.,.78,1.)


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True)
    fire()
    feet()
    local_cues()
    one_shots()
    ambience()

