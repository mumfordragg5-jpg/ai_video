"""
Step 4 of Automated Pipeline: Clean Broadcast Podcast & Documentary Audio Mixer (EBU R128 -14 LUFS)
- Studio-clean narrator voice as the absolute foreground:
    75 Hz high-pass -> subtle warmth/clarity EQ (+1.2 dB @ 180 Hz, +1.4 dB @ 3.2 kHz)
    -> gentle broadcast compression (2.4:1 @ -20 dB) so speech feels warm, close, and effortless.
- Zero synthetic background hum by default (`pad_level=0.0`, Plan A pure documentary voiceover).
  Optional subtle harmonic pad (`--pad-level 0.012`) or real CC0 Foley cues in `assets_shared/sfx_library/`.
- Whisper-soft data-driven musical chapter accents (`shot.music_cue`, scaled by `--accent-scale 0.42`
  so bronze bell / guzheng transitions stay ~24 dB below speech and never startle).
- Automatic two-pass EBU R128 loudness normalization (-14.0 LUFS / -1.5 dBTP) via FFmpeg.
"""
import argparse
import json
import re
import subprocess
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


def build_chapter_harmonic_pad(
    total_n: int,
    sb: dict,
    pad_level: float,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Generate a velvety stereo low-frequency bronze harmonic pad whose tonal root
    evolves smoothly across chapters (every chapter cue or ~180s) so long-form
    15-20 minute videos avoid monotonous single-chord fatigue.
    """
    t_all = np.arange(total_n) / SR
    if pad_level <= 0.0:
        zeros = np.zeros(total_n, dtype=np.float64)
        return zeros, zeros

    # Warm pentatonic bass roots (D2, A1, G1, E2, C2) — subtle documentary shifts
    roots = [73.42, 55.00, 65.41, 82.41, 61.74]

    # Detect chapter boundaries from music_cue or badge transitions spaced >= 75s apart
    boundaries = [0.0]
    for shot in sb.get("shots", []):
        st = float(shot.get("start_sec", 0.0))
        if (shot.get("music_cue") or shot.get("badge")) and st - boundaries[-1] >= 75.0:
            boundaries.append(st)
    total_sec = total_n / SR
    if len(boundaries) == 1 and total_sec > 200.0:
        cur = 180.0
        while cur < total_sec - 40.0:
            boundaries.append(cur)
            cur += 180.0
    boundaries.append(total_sec)

    pad_l = np.zeros(total_n, dtype=np.float64)
    pad_r = np.zeros(total_n, dtype=np.float64)
    xfade_n = int(3.0 * SR)

    for seg_idx in range(len(boundaries) - 1):
        f0 = roots[seg_idx % len(roots)]
        i0 = max(0, int(round(boundaries[seg_idx] * SR)) - (xfade_n // 2 if seg_idx > 0 else 0))
        i1 = min(total_n, int(round(boundaries[seg_idx + 1] * SR)) + (xfade_n // 2 if seg_idx < len(boundaries) - 2 else 0))
        if i1 <= i0:
            continue
        ts = t_all[i0:i1]
        lfo1 = 0.78 + 0.22 * np.sin(TAU * 0.07 * ts)
        lfo2 = 0.82 + 0.18 * np.sin(TAU * 0.05 * ts + 1.4)
        seg_l = (
            0.55 * np.sin(TAU * f0 * ts)
            + 0.30 * np.sin(TAU * (f0 * 1.498) * ts + 0.2)
            + 0.16 * np.sin(TAU * (f0 * 2.000) * ts + 0.7)
            + 0.08 * np.sin(TAU * (f0 * 2.997) * ts + 1.3)
        ) * pad_level * lfo1
        seg_r = (
            0.55 * np.sin(TAU * f0 * ts + 0.08)
            + 0.30 * np.sin(TAU * (f0 * 1.498) * ts + 0.5)
            + 0.16 * np.sin(TAU * (f0 * 2.000) * ts + 1.1)
            + 0.08 * np.sin(TAU * (f0 * 2.997) * ts + 1.9)
        ) * pad_level * lfo2

        env = np.ones(i1 - i0, dtype=np.float64)
        if seg_idx > 0:
            fn = min(xfade_n, len(env) // 2)
            env[:fn] = np.linspace(0.0, 1.0, fn)
        if seg_idx < len(boundaries) - 2:
            fn = min(xfade_n, len(env) // 2)
            env[-fn:] = np.linspace(1.0, 0.0, fn)

        pad_l[i0:i1] += seg_l * env
        pad_r[i0:i1] += seg_r * env

    return pad_l, pad_r


def apply_two_pass_loudnorm(
    in_wav: Path,
    out_wav: Path,
    target_i: float = -14.0,
    target_tp: float = -1.5,
    target_lra: float = 7.0,
) -> dict:
    """Apply broadcast-accurate two-pass FFmpeg EBU R128 loudness normalization."""
    p1_cmd = [
        "ffmpeg", "-y", "-hide_banner",
        "-i", str(in_wav),
        "-af", f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:print_format=json",
        "-f", "null", "-",
    ]
    p1 = subprocess.run(p1_cmd, capture_output=True, text=True, check=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    if not m:
        raise RuntimeError(f"Failed to parse FFmpeg loudnorm pass-1 stats:\n{p1.stderr[-600:]}")
    stats = json.loads(m.group(0))

    af = (
        f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:"
        f"measured_I={stats['input_i']}:"
        f"measured_LRA={stats['input_lra']}:"
        f"measured_TP={stats['input_tp']}:"
        f"measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:"
        f"linear=true:print_format=summary"
    )
    p2_cmd = [
        "ffmpeg", "-y", "-v", "warning",
        "-i", str(in_wav),
        "-af", af,
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
        str(out_wav),
    ]
    subprocess.run(p2_cmd, check=True)
    return stats


def condition_broadcast_voice(voice: np.ndarray, work_dir: Path) -> np.ndarray:
    """
    Apply gentle broadcast podcast vocal conditioning via FFmpeg:
    75 Hz high-pass, subtle warmth (+1.2 dB @ 180 Hz) & presence (+1.4 dB @ 3.2 kHz),
    and smooth 2.4:1 compression so voice stays intimate and consistent without pumping silence.
    """
    raw_v = work_dir / "_voice_cond_in.wav"
    out_v = work_dir / "_voice_cond_out.wav"
    try:
        v_peak = float(np.max(np.abs(voice))) + 1e-9
        # Leave ~5.2 dB headroom before EQ boosts so hot syllables never clip
        sf.write(str(raw_v), (voice / v_peak * 0.55).astype(np.float64), SR, subtype="PCM_16")
        af = (
            "highpass=f=75,"
            "equalizer=f=180:t=q:w=1.0:g=1.2,"
            "equalizer=f=3200:t=q:w=1.2:g=1.4,"
            "acompressor=threshold=-24dB:ratio=2.4:attack=12:release=120:makeup=2.5"
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "warning",
                "-i", str(raw_v),
                "-af", af,
                "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le",
                str(out_v),
            ],
            check=True,
        )
        cond, _ = sf.read(str(out_v), dtype="float64")
        if cond.ndim > 1:
            cond = cond[:, 0]
        if len(cond) < len(voice):
            cond = np.pad(cond, (0, len(voice) - len(cond)))
        elif len(cond) > len(voice):
            cond = cond[:len(voice)]
        return cond
    finally:
        raw_v.unlink(missing_ok=True)
        out_v.unlink(missing_ok=True)


def mix_episode(
    ep_dir: Path,
    pad_level: float = 0.0,
    accent_scale: float = 0.42,
    target_lufs: float = -14.0,
    true_peak: float = -1.5,
    enable_loudnorm: bool = True,
):
    sb = json.loads((ep_dir / "storyboard.json").read_text(encoding="utf-8-sig"))
    voice, sr = sf.read(str(ep_dir / sb["narration_wav"]), dtype="float64")
    if voice.ndim > 1:
        voice = voice[:, 0]
    assert sr == SR, f"Expected {SR}Hz, got {sr}"

    total_n = max(len(voice), int(round(sb["total_duration_sec"] * SR)))
    if len(voice) < total_n:
        voice = np.pad(voice, (0, total_n - len(voice)))

    # Clean broadcast podcast vocal conditioning (warmth + clarity + gentle 2.4:1 compression)
    voice = condition_broadcast_voice(voice, ep_dir / "audio")
    v_peak = np.max(np.abs(voice)) + 1e-9
    voice = voice / v_peak * 0.88

    # Smooth sidechain envelope so accents / optional pad breathe cleanly under speech
    env_v = filt(np.abs(voice), 5.0, "low", order=2)
    env_v = np.clip(env_v / (np.percentile(env_v, 95) + 1e-6), 0.0, 1.0)
    duck = 1.0 - 0.55 * env_v

    # Optional harmonic pad (default 0.0 = zero synthetic hum for clean YouTube documentary sound)
    pad_l, pad_r = build_chapter_harmonic_pad(total_n, sb, pad_level=pad_level)

    accent = np.zeros((2, total_n), dtype=np.float64)
    for shot in sb["shots"]:
        # 1) Whisper-soft data-driven musical chapter cue (~24 dB below active speech)
        mc = shot.get("music_cue")
        if mc and accent_scale > 0.0:
            kind = mc.get("type", "bell")
            wave = soft_bell(int(mc.get("midi", 50))) if kind == "bell" else soft_guzheng_arp()
            pos = int(round((shot["start_sec"] + float(mc.get("offset_sec", 0.05))) * SR))
            g = float(mc.get("gain", 0.22)) * accent_scale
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
    master[0] = voice + pad_l * duck + accent[0] * (0.45 + 0.55 * duck)
    master[1] = voice + pad_r * duck + accent[1] * (0.45 + 0.55 * duck)

    fade_out_n = min(int(0.7 * SR), total_n // 5)
    master[:, -fade_out_n:] *= np.linspace(1.0, 0.0, fade_out_n)

    peak = np.max(np.abs(master)) + 1e-9
    if peak > 0.94:
        master = master / peak * 0.94

    out_wav = ep_dir / "audio" / "master_mix.wav"
    if enable_loudnorm:
        raw_wav = ep_dir / "audio" / "master_mix_pre_norm.wav"
        sf.write(str(raw_wav), master.T, SR, subtype="PCM_16")
        stats = apply_two_pass_loudnorm(raw_wav, out_wav, target_i=target_lufs, target_tp=true_peak)
        raw_wav.unlink(missing_ok=True)
        print(
            f"Mixed & loudnormed studio audio: {out_wav} ({total_n / SR:.2f}s, "
            f"pre={stats['input_i']} LUFS -> target={target_lufs:.1f} LUFS / {true_peak:.1f} dBTP, "
            f"pad={pad_level:.3f}, accent_scale={accent_scale:.2f})"
        )
    else:
        sf.write(str(out_wav), master.T, SR, subtype="PCM_16")
        print(f"Mixed CLEAN studio audio (loudnorm disabled): {out_wav} ({total_n / SR:.2f}s, peak={np.max(np.abs(master)):.3f})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean broadcast podcast voice + soft accents + EBU R128 loudnorm mixer")
    parser.add_argument("episode_dir", nargs="?", default=str(REPO_ROOT / "episodes" / "ep01_dujiangyan_pilot"))
    parser.add_argument("--pad-level", type=float, default=0.0, help="Optional harmonic floor gain (default 0.0 = zero hum)")
    parser.add_argument("--accent-scale", type=float, default=0.42, help="Scale factor for soft chapter bell/harp cues (0 to mute, default 0.42)")
    parser.add_argument("--target-lufs", type=float, default=-14.0, help="Target EBU R128 integrated loudness (default -14.0 LUFS)")
    parser.add_argument("--true-peak", type=float, default=-1.5, help="Target max true peak in dBTP (default -1.5)")
    parser.add_argument("--no-loudnorm", action="store_true", help="Disable two-pass EBU R128 loudness normalization")
    args = parser.parse_args()
    mix_episode(
        Path(args.episode_dir).resolve(),
        pad_level=args.pad_level,
        accent_scale=args.accent_scale,
        target_lufs=args.target_lufs,
        true_peak=args.true_peak,
        enable_loudnorm=not args.no_loudnorm,
    )
