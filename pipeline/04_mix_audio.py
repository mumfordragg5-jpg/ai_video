"""
Step 4 of Automated Pipeline: Clean Studio Audio Mixer (Data-Driven)
- Studio-clean narrator voice as the absolute foreground (75Hz high-pass + peak leveling).
- Subtle, velvety low-frequency pentatonic bronze harmonic pad (~6% floor, zero white-noise hiss).
- Optional real recorded CC0 Foley WAV cues from `assets_shared/sfx_library/<name>.wav` when present.
- Data-driven musical chapter accents read from `shot.music_cue` in storyboard.json.
"""
import argparse
import json
from math import gcd
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, lfilter, resample_poly


REPO_ROOT = Path(__file__).resolve().parent.parent
SFX_LIB_DIR = REPO_ROOT / "assets_shared" / "sfx_library"
SR = 44100
TAU = 2.0 * np.pi


def filt(x: np.ndarray, fc: float, btype: str = "low", order: int = 2) -> np.ndarray:
    wn = np.clip(fc, 20.0, SR * 0.45) / (0.5 * SR)
    b, a = butter(order, wn, btype=btype)
    return lfilter(b, a, x)


def span(dur: float) -> np.ndarray:
    return np.arange(max(1, int(round(dur * SR)))) / SR


def soft_bell(midi: int = 50, dur: float = 3.2) -> np.ndarray:
    t = span(dur)
    f0 = 440.0 * 2.0 ** ((midi - 69) / 12.0)
    y = (
        1.00 * np.sin(TAU * f0 * t) * np.exp(-1.4 * t)
        + 0.35 * np.sin(TAU * f0 * 2.005 * t) * np.exp(-3.0 * t)
        + 0.14 * np.sin(TAU * f0 * 2.76 * t) * np.exp(-5.0 * t)
    )
    return filt(y, 2400, "low") * np.minimum(1.0, t / 0.015) * 0.38


def soft_guzheng_arp(dur: float = 2.6) -> np.ndarray:
    t = span(dur)
    y = np.zeros_like(t)
    for idx, midi in enumerate([62, 66, 69, 74]):  # D F# A D pentatonic
        off = int(idx * 0.09 * SR)
        L = len(t) - off
        tn = np.arange(L) / SR
        f0 = 440.0 * 2.0 ** ((midi - 69) / 12.0)
        note = (
            1.0 * np.sin(TAU * f0 * tn) * np.exp(-2.1 * tn)
            + 0.42 * np.sin(TAU * f0 * 2 * tn) * np.exp(-3.5 * tn)
            + 0.18 * np.sin(TAU * f0 * 3 * tn) * np.exp(-5.2 * tn)
        )
        y[off:] += filt(note, 3200, "low") * np.minimum(1.0, tn / 0.008) * 0.22
    return y


def load_real_sfx(name: str) -> np.ndarray | None:
    """Loads a real recorded CC0 WAV sample if present in assets_shared/sfx_library/."""
    cand = SFX_LIB_DIR / f"{name}.wav"
    if not cand.exists():
        return None
    data, src_sr = sf.read(str(cand), dtype="float64")
    if data.ndim > 1:
        data = data.mean(axis=1)
    if src_sr != SR:
        g = gcd(src_sr, SR)
        data = resample_poly(data, SR // g, src_sr // g)
    peak = np.max(np.abs(data)) + 1e-9
    return data / peak * 0.6


def mix_episode(ep_dir: Path, pad_level: float = 0.036):
    sb = json.loads((ep_dir / "storyboard.json").read_text(encoding="utf-8"))
    voice, sr = sf.read(str(ep_dir / sb["narration_wav"]), dtype="float64")
    if voice.ndim > 1:
        voice = voice[:, 0]
    assert sr == SR, f"Expected {SR}Hz, got {sr}"

    total_n = max(len(voice), int(round(sb["total_duration_sec"] * SR)))
    if len(voice) < total_n:
        voice = np.pad(voice, (0, total_n - len(voice)))

    # Clean studio vocal conditioning: 75Hz high-pass + crisp peak leveling
    voice = filt(voice, 75.0, "high", order=2)
    v_peak = np.max(np.abs(voice)) + 1e-9
    voice = voice / v_peak * 0.88

    # Smooth sidechain envelope so harmonic pad breathes cleanly under speech
    env_v = filt(np.abs(voice), 5.0, "low", order=2)
    env_v = np.clip(env_v / (np.percentile(env_v, 95) + 1e-6), 0.0, 1.0)
    duck = 1.0 - 0.50 * env_v

    # Velvety low-volume warm bronze harmonic pad (zero white-noise hiss!)
    t_all = np.arange(total_n) / SR
    lfo1 = 0.78 + 0.22 * np.sin(TAU * 0.07 * t_all)
    lfo2 = 0.82 + 0.18 * np.sin(TAU * 0.05 * t_all + 1.4)
    pad_l = (
        0.55 * np.sin(TAU * 73.42 * t_all)
        + 0.30 * np.sin(TAU * 110.00 * t_all + 0.2)
        + 0.16 * np.sin(TAU * 146.83 * t_all + 0.7)
        + 0.08 * np.sin(TAU * 220.00 * t_all + 1.3)
    ) * pad_level * lfo1
    pad_r = (
        0.55 * np.sin(TAU * 73.42 * t_all + 0.08)
        + 0.30 * np.sin(TAU * 110.00 * t_all + 0.5)
        + 0.16 * np.sin(TAU * 146.83 * t_all + 1.1)
        + 0.08 * np.sin(TAU * 220.00 * t_all + 1.9)
    ) * pad_level * lfo2

    accent = np.zeros((2, total_n), dtype=np.float64)
    for shot in sb["shots"]:
        # 1) Data-driven musical chapter cue
        mc = shot.get("music_cue")
        if mc:
            kind = mc.get("type", "bell")
            wave = soft_bell(int(mc.get("midi", 50))) if kind == "bell" else soft_guzheng_arp()
            pos = int(round((shot["start_sec"] + float(mc.get("offset_sec", 0.05))) * SR))
            g = float(mc.get("gain", 0.22))
            L = min(len(wave), max(0, total_n - pos))
            if L > 0:
                accent[0, pos:pos + L] += wave[:L] * g * 0.95
                accent[1, pos:pos + L] += wave[:L] * g * 1.05

        # 2) Optional real recorded CC0 Foley WAV cues (only mixed if actual WAV exists in sfx_library!)
        for cue in shot.get("real_sfx", []):
            wav = load_real_sfx(cue["name"])
            if wav is None:
                continue
            pos = int(round((shot["start_sec"] + float(cue.get("offset_sec", 0.0))) * SR))
            g = float(cue.get("gain", 0.25))
            L = min(len(wav), max(0, total_n - pos))
            if L > 0:
                accent[0, pos:pos + L] += wav[:L] * g
                accent[1, pos:pos + L] += wav[:L] * g

    master = np.zeros((2, total_n), dtype=np.float64)
    master[0] = voice + pad_l * duck + accent[0] * (0.65 + 0.35 * duck)
    master[1] = voice + pad_r * duck + accent[1] * (0.65 + 0.35 * duck)

    fade_out_n = min(int(0.7 * SR), total_n // 5)
    master[:, -fade_out_n:] *= np.linspace(1.0, 0.0, fade_out_n)

    peak = np.max(np.abs(master)) + 1e-9
    if peak > 0.94:
        master = master / peak * 0.94

    out_wav = ep_dir / "audio" / "master_mix.wav"
    sf.write(str(out_wav), master.T, SR, subtype="PCM_16")
    print(f"Mixed CLEAN studio audio: {out_wav} ({total_n / SR:.2f}s, peak={np.max(np.abs(master)):.3f})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean studio voice + subtle harmonic pad + real CC0 SFX mixer")
    parser.add_argument("episode_dir", nargs="?", default=str(REPO_ROOT / "episodes" / "ep01_dujiangyan_pilot"))
    parser.add_argument("--pad-level", type=float, default=0.036, help="Subtle harmonic floor gain (0 to disable)")
    args = parser.parse_args()
    mix_episode(Path(args.episode_dir).resolve(), pad_level=args.pad_level)
