"""
Step 1 of Automated Pipeline: Audio-First Narration Generation & Exact Shot Timing
Uses offline Kokoro-82M ONNX (am_michael / bm_george documentary male voice) —
portable across any Windows/Linux machine (zero hardcoded drive paths).
Supports:
  - `tts_text` phonetic override per shot (keeps on-screen spelling accurate while fixing proper noun pronunciation)
  - Auto-downloading Kokoro-82M int8 ONNX + voices binary with proxy & domestic mirror fallback
"""
import argparse
import json
import os
import socket
import sys
import time
from math import gcd
from pathlib import Path

import numpy as np
import requests
import soundfile as sf
from scipy.signal import resample_poly


REPO_ROOT = Path(__file__).resolve().parent.parent
MODEL_DIR = REPO_ROOT / ".tools" / "kokoro_models"
MODEL_FILES = {
    "voices-v1.0.bin": [
        "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
        "https://ghfast.top/https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
    ],
    "kokoro-v1.0.int8.onnx": [
        "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx",
        "https://ghfast.top/https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx",
    ],
}


def detect_proxy() -> str | None:
    env_p = os.environ.get("AI_VIDEO_PROXY") or os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY")
    if env_p:
        return env_p
    for port in (7897, 7890, 10809):
        s = socket.socket()
        s.settimeout(0.3)
        try:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return f"http://127.0.0.1:{port}"
        finally:
            s.close()
    return None


def ensure_models():
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    proxy_url = detect_proxy()
    proxies = {"http": proxy_url, "https": proxy_url} if proxy_url else None

    for fname, urls in MODEL_FILES.items():
        dst = MODEL_DIR / fname
        if dst.exists() and dst.stat().st_size > 1_000_000:
            print(f"[OK] Model ready: {dst.name} ({dst.stat().st_size / 1e6:.1f} MB)")
            continue

        downloaded = False
        for u in urls:
            try:
                use_p = proxies if "ghfast.top" not in u else None
                print(f"Downloading {fname} from {u} (proxy={bool(use_p)}) ...", flush=True)
                t0 = time.time()
                with requests.get(u, proxies=use_p, stream=True, timeout=(15, 30)) as r:
                    r.raise_for_status()
                    tmp = dst.with_suffix(".tmp")
                    got = 0
                    with open(tmp, "wb") as f:
                        for chunk in r.iter_content(chunk_size=262144):
                            if chunk:
                                f.write(chunk)
                                got += len(chunk)
                    tmp.replace(dst)
                print(f"  Saved {fname}: {got / 1e6:.1f} MB in {time.time() - t0:.1f}s", flush=True)
                downloaded = True
                break
            except Exception as e:
                print(f"  Attempt failed: {e}", flush=True)
        if not downloaded:
            raise RuntimeError(f"Failed to download {fname}. Check proxy or network and retry.")


def to_44100(samples: np.ndarray, src_sr: int, dst_sr: int = 44100) -> np.ndarray:
    if src_sr == dst_sr:
        return samples.astype(np.float32)
    g = gcd(src_sr, dst_sr)
    return resample_poly(samples, dst_sr // g, src_sr // g).astype(np.float32)


def trim_silence(data: np.ndarray, sr: int, threshold: float = 0.005, lead_s: float = 0.03, tail_s: float = 0.07):
    idx = np.where(np.abs(data) > threshold)[0]
    if len(idx) > 0:
        s0 = max(0, int(idx[0] - lead_s * sr))
        s1 = min(len(data), int(idx[-1] + tail_s * sr))
        data = data[s0:s1]
    return data


def build_episode_narration(ep_dir: Path):
    ensure_models()
    from kokoro_onnx import Kokoro

    plan_path = ep_dir / "script_plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))

    audio_dir = ep_dir / "audio" / "lines"
    audio_dir.mkdir(parents=True, exist_ok=True)

    voice = plan.get("kokoro_voice", "am_michael")
    speed = float(plan.get("kokoro_speed", 1.12))
    fps = int(plan.get("fps", 30))
    target_sr = 44100

    kokoro = Kokoro(
        str(MODEL_DIR / "kokoro-v1.0.int8.onnx"),
        str(MODEL_DIR / "voices-v1.0.bin"),
    )

    cursor = 0.0
    timeline_shots = []
    full_voice = []

    # Small opening lead-in so Frame 1 hero title card hits cleanly
    lead_in_sec = float(plan.get("lead_in_sec", 0.25))
    full_voice.append(np.zeros(int(round(lead_in_sec * target_sr)), dtype=np.float32))
    cursor += lead_in_sec

    for idx, shot in enumerate(plan["shots"]):
        sid = shot["id"]
        wav_path = audio_dir / f"{idx:02d}_{sid}.wav"
        print(f"[{idx + 1:02d}/{len(plan['shots'])}] Kokoro ({voice} @ {speed}x) -> {sid}", flush=True)
        spoken = shot.get("tts_text") or shot["narration"]
        samples, src_sr = kokoro.create(spoken, voice=voice, speed=speed, lang="en-us")
        samples = to_44100(samples, src_sr, target_sr)
        samples = trim_silence(samples, target_sr)
        sf.write(str(wav_path), samples, target_sr, subtype="PCM_16")

        speech_dur = len(samples) / target_sr
        pad_after = float(shot.get("pad_after_sec", 0.35))
        min_dur = float(shot.get("min_dur_sec", 0.0))
        shot_dur = max(speech_dur + pad_after, min_dur)

        if idx == 0:
            start_sec = 0.0
            end_sec = round(cursor + shot_dur, 3)
            actual_pad = end_sec - lead_in_sec - speech_dur
        else:
            start_sec = round(cursor, 3)
            end_sec = round(cursor + shot_dur, 3)
            actual_pad = (end_sec - start_sec) - speech_dur

        pad_samples = max(0, int(round(actual_pad * target_sr)))
        full_voice.append(samples)
        full_voice.append(np.zeros(pad_samples, dtype=np.float32))

        entry = dict(shot)
        entry["audio_file"] = str(wav_path.relative_to(ep_dir)).replace("\\", "/")
        entry["speech_dur_sec"] = round(speech_dur, 3)
        entry["start_sec"] = start_sec
        entry["end_sec"] = end_sec
        entry["duration_sec"] = round(end_sec - start_sec, 3)
        entry["start_frame"] = int(round(start_sec * fps))
        entry["end_frame"] = int(round(end_sec * fps))
        timeline_shots.append(entry)
        cursor = end_sec
        print(f"    speech={speech_dur:.2f}s | shot={start_sec:.2f}s -> {end_sec:.2f}s ({entry['duration_sec']:.2f}s)")

    voice_concat = np.concatenate(full_voice)
    voice_out = ep_dir / "audio" / "narration_full.wav"
    sf.write(str(voice_out), voice_concat, target_sr, subtype="PCM_16")

    storyboard = {
        "episode_id": plan["episode_id"],
        "channel": plan["channel"],
        "title": plan["title"],
        "fps": fps,
        "width": plan["width"],
        "height": plan["height"],
        "voice": f"kokoro:{voice}",
        "kokoro_speed": speed,
        "cover": plan.get("cover", {}),
        "total_duration_sec": round(cursor, 3),
        "total_frames": int(round(cursor * fps)),
        "narration_wav": "audio/narration_full.wav",
        "shots": timeline_shots,
    }
    sb_path = ep_dir / "storyboard.json"
    sb_path.write_text(json.dumps(storyboard, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nDONE! Total duration: {cursor:.2f}s ({storyboard['total_frames']} frames)")
    print(f"Wrote: {sb_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Audio-first Kokoro narration synthesis & timeline builder")
    parser.add_argument("episode_dir", nargs="?", default=str(REPO_ROOT / "episodes" / "ep01_dujiangyan_pilot"))
    parser.add_argument("--download-only", action="store_true", help="Only download Kokoro ONNX models and exit")
    args = parser.parse_args()
    if args.download_only:
        ensure_models()
    else:
        build_episode_narration(Path(args.episode_dir).resolve())
