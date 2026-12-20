"""Bake periodic wind-wave slopes (RG) and a streaked foam field (B).

Run with Python, NumPy and Pillow. The tile is data, sampled in linear space.
Derive both slopes from the same height spectrum so the small reflections
follow coherent wavelets even while the large Gerstner waves turn.
"""
from pathlib import Path
import numpy as np
from PIL import Image


def make_tile(size=512):
    rng = np.random.default_rng(71026)
    kx = np.fft.rfftfreq(size)[None, :] * size
    kz = np.fft.fftfreq(size)[:, None] * size

    def spectrum(peak, spread, stretch):
        freq = np.hypot(kx * stretch, kz)
        band = np.exp(-.5 * (np.log(np.maximum(freq, .01) / peak) / spread) ** 2)
        return np.fft.rfft2(rng.standard_normal((size, size))) * band

    def unit(f):
        s = np.fft.irfft2(f)
        return s / s.std()

    waves = spectrum(13, .49, 1.85) + .043 * spectrum(46, .38, 1.42)
    sx, sz = unit(-1j * kx * waves), unit(-1j * kz * waves)
    # Narrow, branching filaments between irregular pools of open water.
    bands = unit(spectrum(7, .54, 2.1))
    cells = unit(spectrum(23, .53, 1.38))
    spray = unit(spectrum(94, .43, 1.17))
    lace = np.exp(-3.5 * np.abs(bands + cells * .42 + spray * .10))
    foam = .28 + .51 * lace + .13 * cells + .098 * spray + .095 * bands
    data = np.stack((.5 + .139 * sx, .5 + .139 * sz, foam), axis=2)
    return np.rint(np.clip(data, 0, 1) * 255).astype(np.uint8)


if __name__ == "__main__":
    dest = Path(__file__).resolve().parents[1] / "godot/assets/surfaces/WindSea.png"
    Image.fromarray(make_tile()).save(dest)
