import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

DUR, SR = 10, 44100
TAU = 2 * np.pi
N_SAMPLES = int(round(DUR * SR))
rng = np.random.default_rng(256)
span = lambda d: np.arange(int(round(d * SR))) / SR
def filt(x, fc, btype='low'):
    return lfilter(*butter(2, np.clip(fc, 20, SR * 0.45) / (0.5 * SR), btype=btype), x)

mix = np.zeros((2, N_SAMPLES), dtype=np.float64)
def put(x, t0, g=1.0, pan=0.5):
    i = max(0, int(round(t0 * SR)))
    n = max(0, min(len(x), N_SAMPLES - i))
    if n > 0:
        mix[0, i:i + n] += x[:n] * g * (1 - pan)
        mix[1, i:i + n] += x[:n] * g * pan

# 1. Stereophonic rushing Min River ambience (swells closer in Shot 2)
t_all = span(DUR)
env_river = 0.45 + 0.35 * np.exp(-((t_all - 5.2) / 2.2) ** 2) + 0.18 * np.exp(-((t_all - 8.2) / 1.5) ** 2)
fade = np.minimum(1.0, t_all / 0.35) * np.minimum(1.0, (DUR - t_all) / 0.6)
for ch, seed_off, fc_hi in [(0, 11, 1450), (1, 29, 1650)]:
    w = rng.standard_normal(N_SAMPLES)
    bed = filt(filt(w, fc_hi, 'low'), 180, 'high')
    rumble = filt(w, 130, 'low') * 0.55
    mix[ch] += (bed * 0.16 + rumble * 0.18) * env_river * fade

# 2. Deep cinematic warm bronze drone (D2 + A2)
drone = (
    0.55 * np.sin(TAU * 73.42 * t_all)
    + 0.30 * np.sin(TAU * 110.0 * t_all + 0.4)
    + 0.14 * np.sin(TAU * 146.83 * t_all + 1.1)
) * (0.20 + 0.08 * np.sin(TAU * 0.22 * t_all)) * fade
mix[0] += drone * 0.52
mix[1] += drone * 0.48

# 3. Ancient bronze bell (Bianzhong) with slight inharmonic metallic partials
def bell(midi, dur):
    t = span(dur)
    f0 = 440.0 * 2.0 ** ((midi - 69) / 12.0)
    y = (
        1.00 * np.sin(TAU * f0 * t) * np.exp(-1.25 * t)
        + 0.42 * np.sin(TAU * f0 * 2.01 * t) * np.exp(-2.6 * t)
        + 0.24 * np.sin(TAU * f0 * 2.76 * t) * np.exp(-4.2 * t)
        + 0.12 * np.sin(TAU * f0 * 4.07 * t) * np.exp(-7.0 * t)
    )
    return y * np.minimum(1.0, t / 0.008)

# 4. Guzheng pentatonic pluck (D major pentatonic: D E F# A B)
def pluck(midi, dur):
    t = span(dur)
    f0 = 440.0 * 2.0 ** ((midi - 69) / 12.0)
    y = np.zeros_like(t)
    for k, a in [(1, 1.0), (2, 0.55), (3, 0.32), (4, 0.18), (5, 0.09)]:
        y += a * np.sin(TAU * f0 * k * t + 0.15 * k) * np.exp(-(2.4 + 1.4 * k) * t)
    return filt(y, 4200, 'low') * np.minimum(1.0, t / 0.004)

# 5. Low taiko / shot-cut impact
def boom(dur=1.4):
    t = span(dur)
    f = 95.0 * np.exp(-4.5 * t) + 38.0
    return np.sin(TAU * np.cumsum(f) / SR) * np.exp(-3.0 * t) * np.minimum(1.0, t / 0.006)

# Shot cuts + bronze chime & pentatonic score cues
for t0, g in [(0.02, 0.72), (3.50, 0.58), (7.20, 0.62)]:
    put(boom(1.4), t0, g, 0.5)

BELL_CUES = [
    (0.05, 50, 3.8, 0.50, 0.42),  # D3 opening chime
    (3.52, 57, 3.4, 0.42, 0.58),  # A3 cutaway reveal
    (7.22, 62, 2.7, 0.48, 0.48),  # D4 gorge finale
]
for t0, m, d, g, pan in BELL_CUES:
    put(bell(m, d), t0, g, pan)

PLUCK_CUES = [
    (0.65, 62, 1.4, 0.24, 0.32),
    (1.15, 66, 1.4, 0.22, 0.66),
    (1.65, 69, 1.6, 0.25, 0.40),
    (2.30, 74, 1.8, 0.23, 0.62),
    (3.95, 64, 1.3, 0.22, 0.30),
    (4.45, 69, 1.3, 0.24, 0.70),
    (4.95, 71, 1.5, 0.24, 0.38),
    (5.55, 74, 1.6, 0.25, 0.64),
    (6.25, 69, 1.5, 0.21, 0.45),
    (7.65, 66, 1.6, 0.24, 0.34),
    (8.15, 69, 1.6, 0.26, 0.66),
    (8.65, 74, 1.3, 0.28, 0.50),
]
for t0, m, d, g, pan in PLUCK_CUES:
    put(pluck(m, d), t0, g, pan)

# Gentle stereo delay tail for canyon space
d1, d2 = int(0.24 * SR), int(0.39 * SR)
wet = np.zeros_like(mix)
wet[0, d1:] += mix[1, :-d1] * 0.22
wet[1, d2:] += mix[0, :-d2] * 0.18
mix += filt(wet, 2600, 'low')
mix *= fade

peak = float(np.max(np.abs(mix)))
assert np.isfinite(peak) and peak > 1e-3 and mix.shape == (2, N_SAMPLES)
wavfile.write('build/audio.wav', SR, (mix.T / max(peak, 1.0) * 0.88 * 32767).astype(np.int16))
