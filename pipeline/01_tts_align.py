"""
Step 1 of Automated Pipeline: Audio-First Narration Generation & Exact Shot Timing.

The default backend is offline Kokoro-82M ONNX. CosyVoice3 can be selected for
local GPU narration with ``--tts-backend cosyvoice``. Both backends produce the
same per-shot WAV files and storyboard schema, so the rest of the pipeline is
unchanged.

Supports:
  - `tts_text` phonetic override per shot
  - Kokoro model auto-download with proxy and mirror fallback
  - CosyVoice cross-lingual English narration from a local reference WAV
"""
import argparse
import hashlib
import json
import os
import socket
import sys
import tempfile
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


class KokoroSynthesizer:
    """Expose Kokoro through the common create(text) interface."""

    backend_name = "kokoro"

    def __init__(self, voice: str, speed: float):
        ensure_models()
        from kokoro_onnx import Kokoro

        self.voice = voice
        self.speed = speed
        self.model = Kokoro(
            str(MODEL_DIR / "kokoro-v1.0.int8.onnx"),
            str(MODEL_DIR / "voices-v1.0.bin"),
        )

    def create(self, text: str) -> tuple[np.ndarray, int]:
        samples, src_sr = self.model.create(
            text,
            voice=self.voice,
            speed=self.speed,
            lang="en-us",
        )
        return np.asarray(samples, dtype=np.float32), int(src_sr)


class CosyVoiceSynthesizer:
    """CosyVoice3 cross-lingual English TTS adapter."""

    backend_name = "cosyvoice"

    def __init__(
        self,
        root: Path | None,
        model_dir: Path,
        prompt_wav: Path,
        speed: float,
        fp16: bool = True,
    ):
        # Numba (imported through Matcha-TTS/librosa) creates its first cache
        # files while loading the model. Some Windows profiles point TEMP at a
        # protected or stale user directory, so keep this runtime cache local
        # to the project instead of installing anything into that profile.
        runtime_tmp = REPO_ROOT / ".tools" / "cosyvoice_tmp"
        runtime_tmp.mkdir(parents=True, exist_ok=True)
        for variable in ("TEMP", "TMP", "TMPDIR"):
            os.environ[variable] = str(runtime_tmp)
        numba_cache = runtime_tmp / "numba_cache"
        numba_cache.mkdir(parents=True, exist_ok=True)
        os.environ["NUMBA_CACHE_DIR"] = str(numba_cache)
        tempfile.tempdir = None

        if root is not None:
            root = root.resolve()
            if not root.exists():
                raise FileNotFoundError(f"COSYVOICE_ROOT does not exist: {root}")
            # CosyVoice imports Matcha-TTS from its source checkout.
            sys.path.insert(0, str(root))
            matcha_root = root / "third_party" / "Matcha-TTS"
            if matcha_root.exists():
                sys.path.insert(0, str(matcha_root))

        try:
            from cosyvoice.cli.cosyvoice import AutoModel
        except Exception as exc:
            raise RuntimeError(
                "Cannot import CosyVoice. Pass --cosyvoice-root pointing to the "
                "CosyVoice source checkout and ensure its site-packages are available."
            ) from exc

        model_dir = model_dir.resolve()
        prompt_wav = prompt_wav.resolve()
        if not model_dir.exists():
            raise FileNotFoundError(f"CosyVoice model directory does not exist: {model_dir}")
        if not prompt_wav.exists():
            raise FileNotFoundError(f"CosyVoice prompt audio does not exist: {prompt_wav}")
        config_name = "cosyvoice3.yaml" if (model_dir / "cosyvoice3.yaml").exists() else "cosyvoice.yaml"
        required_files = [config_name, "llm.pt", "flow.pt", "hift.pt"]
        missing = [name for name in required_files if not (model_dir / name).exists()]
        if missing:
            raise FileNotFoundError(
                f"CosyVoice model is incomplete at {model_dir}. Missing: {', '.join(missing)}"
            )

        self.model_dir = model_dir
        self.prompt_wav = prompt_wav
        self.speed = speed
        print(f"Loading CosyVoice model: {model_dir}", flush=True)
        self.model = AutoModel(model_dir=str(model_dir), fp16=fp16)
        self.sample_rate = int(self.model.sample_rate)
        print(
            f"CosyVoice ready: sample_rate={self.sample_rate}, fp16={fp16}, prompt={prompt_wav.name}",
            flush=True,
        )

    def create(self, text: str) -> tuple[np.ndarray, int]:
        # CosyVoice3 requires the end-of-prompt marker in every synthesis text.
        # Match the upstream example's instruction prefix and leave the text
        # itself intact so the episode's phonetic override remains effective.
        prefix = "You are a helpful assistant.<|endofprompt|>"
        spoken = text if "<|endofprompt|>" in text else f"{prefix}{text}"
        chunks: list[np.ndarray] = []
        for result in self.model.inference_cross_lingual(
            spoken,
            str(self.prompt_wav),
            stream=False,
            speed=self.speed,
        ):
            speech = result["tts_speech"]
            if hasattr(speech, "detach"):
                speech = speech.detach().float().cpu().numpy()
            speech = np.asarray(speech, dtype=np.float32)
            if speech.ndim == 2:
                speech = speech[0]
            chunks.append(speech.reshape(-1))

        if not chunks:
            raise RuntimeError("CosyVoice returned no audio for the current shot")
        return np.concatenate(chunks), self.sample_rate


def _first_existing(paths: list[Path]) -> Path | None:
    return next((p for p in paths if p.exists()), None)


def resolve_cosyvoice_config(
    root_arg: str | None,
    model_arg: str | None,
    prompt_arg: str | None,
) -> tuple[Path | None, Path, Path]:
    """Resolve CosyVoice paths from CLI, environment, or standard layout."""
    root_value = root_arg or os.environ.get("COSYVOICE_ROOT")
    root = Path(root_value).expanduser() if root_value else None

    model_value = model_arg or os.environ.get("COSYVOICE_MODEL_DIR")
    if model_value:
        model_dir = Path(model_value).expanduser()
    elif root is not None:
        model_dir = root / "pretrained_models" / "Fun-CosyVoice3-0.5B"
    else:
        raise ValueError(
            "CosyVoice requires --cosyvoice-root or --cosyvoice-model-dir "
            "(or COSYVOICE_ROOT/COSYVOICE_MODEL_DIR)."
        )

    if root is None:
        candidate = model_dir.parent.parent
        if (candidate / "cosyvoice").exists():
            root = candidate

    prompt_value = prompt_arg or os.environ.get("COSYVOICE_PROMPT_WAV")
    if prompt_value:
        prompt_wav = Path(prompt_value).expanduser()
    elif root is not None:
        prompt_wav = _first_existing(
            [
                root / "voice-my-women-English.mp3",
                root / "voice-my-001_48k.wav",
                root / "asset" / "cross_lingual_prompt.wav",
                root / "asset" / "zero_shot_prompt.wav",
            ]
        )
        if prompt_wav is None:
            raise FileNotFoundError(
                "No CosyVoice prompt audio found. Pass --cosyvoice-prompt-wav explicitly."
            )
    else:
        raise ValueError("CosyVoice prompt audio requires --cosyvoice-prompt-wav or COSYVOICE_PROMPT_WAV")

    return root, model_dir, prompt_wav


def build_episode_narration(
    ep_dir: Path,
    tts_backend: str = "kokoro",
    cosyvoice_root: str | None = None,
    cosyvoice_model_dir: str | None = None,
    cosyvoice_prompt_wav: str | None = None,
    cosyvoice_fp32: bool = False,
    storyboard_copy: str | None = None,
    force_tts: bool = False,
):
    plan_path = ep_dir / "script_plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))

    audio_dir = ep_dir / "audio" / "lines"
    audio_dir.mkdir(parents=True, exist_ok=True)
    cache_path = audio_dir / "tts_cache.json"
    tts_cache: dict = {}
    if not force_tts and cache_path.exists():
        try:
            tts_cache = json.loads(cache_path.read_text(encoding="utf-8-sig"))
        except Exception:
            tts_cache = {}

    voice = plan.get("kokoro_voice", "am_michael")
    fps = int(plan.get("fps", 30))
    target_sr = 44100

    synthesizer = None
    if tts_backend == "kokoro":
        speed = float(plan.get("kokoro_speed", 1.12))
        voice_label = f"kokoro:{voice}"
        cache_scope = f"kokoro|{voice}|{speed:.3f}"
    elif tts_backend == "cosyvoice":
        # Default 1.08x raises CosyVoice3 from ~123 WPM into the ~135-145 WPM documentary sweet spot
        speed = float(plan.get("cosyvoice_speed", 1.08))
        root, model_dir, prompt_wav = resolve_cosyvoice_config(
            cosyvoice_root,
            cosyvoice_model_dir,
            cosyvoice_prompt_wav,
        )
        voice_label = f"cosyvoice:{model_dir.name}"
        cache_scope = f"cosyvoice|{model_dir.name}|{prompt_wav.name}|{speed:.3f}"
    else:
        raise ValueError(f"Unsupported TTS backend: {tts_backend}")

    def ensure_synthesizer():
        nonlocal synthesizer
        if synthesizer is not None:
            return synthesizer
        if tts_backend == "kokoro":
            synthesizer = KokoroSynthesizer(voice=voice, speed=speed)
        else:
            synthesizer = CosyVoiceSynthesizer(
                root=root,
                model_dir=model_dir,
                prompt_wav=prompt_wav,
                speed=speed,
                fp16=not cosyvoice_fp32,
            )
        return synthesizer

    cursor = 0.0
    timeline_shots = []
    full_voice = []
    cache_hits = 0

    # Small opening lead-in so Frame 1 hero title card hits cleanly
    lead_in_sec = float(plan.get("lead_in_sec", 0.25))
    full_voice.append(np.zeros(int(round(lead_in_sec * target_sr)), dtype=np.float32))
    cursor += lead_in_sec

    for idx, shot in enumerate(plan["shots"]):
        sid = shot["id"]
        wav_path = audio_dir / f"{idx:02d}_{sid}.wav"
        display_voice = voice if tts_backend == "kokoro" else voice_label.split(":", 1)[1]
        spoken = shot.get("tts_text") or shot["narration"]
        sig = hashlib.sha256(f"{cache_scope}|{spoken}".encode("utf-8")).hexdigest()[:16]

        cached = tts_cache.get(sid)
        if not force_tts and cached and cached.get("sig") == sig and wav_path.exists():
            samples, loaded_sr = sf.read(str(wav_path), dtype="float32")
            if samples.ndim > 1:
                samples = samples[:, 0]
            if loaded_sr != target_sr:
                samples = to_44100(samples, loaded_sr, target_sr)
            cache_hits += 1
            print(f"[{idx + 1:02d}/{len(plan['shots'])}] [CACHE] {sid} ({len(samples)/target_sr:.2f}s)", flush=True)
        else:
            print(
                f"[{idx + 1:02d}/{len(plan['shots'])}] {tts_backend} ({display_voice} @ {speed}x) -> {sid}",
                flush=True,
            )
            samples, src_sr = ensure_synthesizer().create(spoken)
            samples = to_44100(samples, src_sr, target_sr)
            samples = trim_silence(samples, target_sr)
            sf.write(str(wav_path), samples, target_sr, subtype="PCM_16")
            tts_cache[sid] = {"sig": sig, "wav": wav_path.name}
            cache_path.write_text(json.dumps(tts_cache, indent=2, ensure_ascii=False), encoding="utf-8")

        speech_dur = len(samples) / target_sr
        pad_after = float(shot.get("pad_after_sec", 0.22))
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
        "voice": voice_label,
        "tts_backend": tts_backend,
        "tts_speed": speed,
        "lead_in_sec": lead_in_sec,
        "cover": plan.get("cover", {}),
        "total_duration_sec": round(cursor, 3),
        "total_frames": int(round(cursor * fps)),
        "narration_wav": "audio/narration_full.wav",
        "shots": timeline_shots,
    }
    sb_json = json.dumps(storyboard, indent=2, ensure_ascii=False)
    sb_path = ep_dir / "storyboard.json"
    sb_path.write_text(sb_json, encoding="utf-8")
    print(f"\nDONE! Total duration: {cursor:.2f}s ({storyboard['total_frames']} frames) | cache_hits={cache_hits}/{len(plan['shots'])}")
    print(f"Wrote: {sb_path}")
    if storyboard_copy:
        copy_path = Path(storyboard_copy)
        if not copy_path.is_absolute():
            copy_path = ep_dir / copy_path
        copy_path.parent.mkdir(parents=True, exist_ok=True)
        copy_path.write_text(sb_json, encoding="utf-8")
        print(f"Saved storyboard copy: {copy_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Audio-first narration synthesis & timeline builder")
    parser.add_argument("episode_dir", nargs="?", default=str(REPO_ROOT / "episodes" / "ep01_dujiangyan_pilot"))
    parser.add_argument("--tts-backend", choices=["kokoro", "cosyvoice"], default="kokoro")
    parser.add_argument("--download-only", action="store_true", help="Only download Kokoro ONNX models and exit")
    parser.add_argument("--cosyvoice-root", default=None, help="CosyVoice source checkout")
    parser.add_argument("--cosyvoice-model-dir", default=None, help="CosyVoice model directory")
    parser.add_argument("--cosyvoice-prompt-wav", default=None, help="Reference audio file for CosyVoice cross-lingual TTS")
    parser.add_argument("--cosyvoice-fp32", action="store_true", help="Disable fp16 for CosyVoice")
    parser.add_argument("--storyboard-copy", default=None, help="Optional extra filename/path to persist a copy of storyboard.json")
    parser.add_argument("--force-tts", action="store_true", help="Ignore per-shot TTS cache and regenerate every shot")
    args = parser.parse_args()
    if args.download_only:
        if args.tts_backend == "kokoro":
            ensure_models()
        else:
            root, model_dir, prompt_wav = resolve_cosyvoice_config(
                args.cosyvoice_root,
                args.cosyvoice_model_dir,
                args.cosyvoice_prompt_wav,
            )
            print(f"[OK] CosyVoice root: {root}")
            print(f"[OK] CosyVoice model: {model_dir}")
            print(f"[OK] CosyVoice prompt: {prompt_wav}")
    else:
        build_episode_narration(
            Path(args.episode_dir).resolve(),
            tts_backend=args.tts_backend,
            cosyvoice_root=args.cosyvoice_root,
            cosyvoice_model_dir=args.cosyvoice_model_dir,
            cosyvoice_prompt_wav=args.cosyvoice_prompt_wav,
            cosyvoice_fp32=args.cosyvoice_fp32,
            storyboard_copy=args.storyboard_copy,
            force_tts=args.force_tts,
        )
