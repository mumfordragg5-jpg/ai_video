"""
Step 8 of Automated Pipeline: Vertical 9:16 (1080x1920) YouTube Shorts / TikTok Slicer
Slices selected high-retention shot sequences from a finished clean master MP4 using exact
storyboard timestamps, wraps them into a broadcast-grade 9:16 vertical stage:
  - Blurred, color-matched ambient 9:16 background (zero black bars)
  - Flexible center hero stage:
      * "16:9" (default, 1080x608 at y=560): preserves full width + 3-column bronze stats cards
      * "4:3"  (1080x810 at y=475): larger 42% vertical frame for pure action shots without wide stats
  - Optional standalone voiced Hook intro (`hook_wav` + `hook_text`) prepended cleanly before main clip
  - Crisp Playwright RGBA top hook banner + bronze borders + bottom funnel CTA pill (looped persistently!)
  - Remapped high-impact vertical ASS captions (placed cleanly below stage) + matching SRT
  - Continuous unbroken bronze ambient bed when pure `audio/narration_full.wav` is available
    (avoids background-music stutter at jump cuts!), plus smooth 0.05s cross-fades
  - Built-in two-pass EBU R128 loudness normalization (-14.0 LUFS / -1.5 dBTP)
  - Automated ffprobe + EBU R128 QC verification + 4-frame visual QC strip per Short

Usage:
  python pipeline/08_render_shorts.py --episode episodes/ep01_dujiangyan_full \
      --config episodes/ep01_dujiangyan_full/shorts_plan.json
"""
import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, lfilter


REPO_ROOT = Path(__file__).resolve().parent.parent
SR = 44100
TAU = 2.0 * np.pi


def load_module(py_name: str, mod_name: str):
    mod_path = Path(__file__).resolve().parent / py_name
    spec = importlib.util.spec_from_file_location(mod_name, mod_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def ffprobe_info(mp4_path: Path) -> dict:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels,duration",
        "-of", "json",
        str(mp4_path),
    ]
    out = subprocess.check_output(cmd, text=True)
    return json.loads(out)


def measure_lufs(media_path: Path) -> tuple[float | None, float | None]:
    cmd = [
        "ffmpeg", "-hide_banner", "-nostats",
        "-i", str(media_path),
        "-vn", "-af", "ebur128=peak=true",
        "-f", "null", "-",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    tail = res.stderr[res.stderr.rfind("Summary:"):] if "Summary:" in res.stderr else res.stderr[-1200:]
    m_i = re.search(r"I:\s+(-?\d+(?:\.\d+)?)\s+LUFS", tail)
    m_tp = re.search(r"Peak:\s+(-?\d+(?:\.\d+)?)\s+dBFS", tail)
    return (float(m_i.group(1)) if m_i else None), (float(m_tp.group(1)) if m_tp else None)


def apply_two_pass_loudnorm(in_wav: Path, out_wav: Path, target_i: float = -14.0, target_tp: float = -1.5) -> None:
    p1 = subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner",
            "-i", str(in_wav),
            "-af", f"loudnorm=I={target_i}:TP={target_tp}:LRA=7.0:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    if not m:
        raise RuntimeError(f"Failed to parse loudnorm stats:\n{p1.stderr[-500:]}")
    st = json.loads(m.group(0))
    af = (
        f"loudnorm=I={target_i}:TP={target_tp}:LRA=7.0:"
        f"measured_I={st['input_i']}:measured_LRA={st['input_lra']}:"
        f"measured_TP={st['input_tp']}:measured_thresh={st['input_thresh']}:"
        f"offset={st['target_offset']}:linear=true"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "warning",
            "-i", str(in_wav),
            "-af", af,
            "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
            str(out_wav),
        ],
        check=True,
    )


def build_continuous_short_audio(
    voice_wav: Path,
    segments: list[tuple[float, float]],
    out_wav: Path,
    hook_wav: Path | None = None,
    pad_level: float = 0.0,
) -> float:
    """
    Build a click-free broadcast-clean stereo audio track for a Short by slicing pure voice narration
    (plus optional voiced hook intro), applying subtle podcast EQ + 2.4:1 compression, optional pad
    (default 0.0 = zero synthetic hum), and two-pass -14.0 LUFS EBU R128 loudnorm.
    """
    voice_src, sr = sf.read(str(voice_wav), dtype="float64")
    if voice_src.ndim > 1:
        voice_src = voice_src[:, 0]
    assert sr == SR, f"Expected {SR}Hz narration wav, got {sr}"

    chunks: list[np.ndarray] = []
    if hook_wav and hook_wav.exists():
        hv, hsr = sf.read(str(hook_wav), dtype="float64")
        if hv.ndim > 1:
            hv = hv[:, 0]
        if hsr != SR:
            raise ValueError(f"Hook wav must be {SR}Hz, got {hsr}")
        chunks.append(hv)
        chunks.append(np.zeros(int(0.18 * SR), dtype=np.float64))

    for idx, (t0, t1) in enumerate(segments):
        i0 = max(0, int(round(t0 * SR)))
        i1 = min(len(voice_src), int(round(t1 * SR)))
        seg = voice_src[i0:i1].copy()
        if len(seg) < 100:
            continue
        fn_in = min(int(0.03 * SR), len(seg) // 4)
        fn_out = min(int(0.04 * SR), len(seg) // 4)
        if idx > 0 and fn_in > 0:
            seg[:fn_in] *= np.linspace(0.0, 1.0, fn_in)
        if fn_out > 0:
            seg[-fn_out:] *= np.linspace(1.0, 0.0, fn_out)
        chunks.append(seg)

    voice = np.concatenate(chunks)
    # Apply broadcast vocal conditioning (75Hz HPF + subtle warmth/presence EQ + 2.4:1 compressor)
    v_in = out_wav.with_suffix(".voice_in.wav")
    v_out = out_wav.with_suffix(".voice_cond.wav")
    try:
        sf.write(str(v_in), (voice / (np.max(np.abs(voice)) + 1e-9) * 0.55), SR, subtype="PCM_16")
        af_v = (
            "highpass=f=75,"
            "equalizer=f=180:t=q:w=1.0:g=1.2,"
            "equalizer=f=3200:t=q:w=1.2:g=1.4,"
            "acompressor=threshold=-24dB:ratio=2.4:attack=12:release=120:makeup=2.5"
        )
        subprocess.run(
            ["ffmpeg", "-y", "-v", "warning", "-i", str(v_in), "-af", af_v, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(v_out)],
            check=True,
        )
        voice, _ = sf.read(str(v_out), dtype="float64")
        if voice.ndim > 1:
            voice = voice[:, 0]
    finally:
        v_in.unlink(missing_ok=True)
        v_out.unlink(missing_ok=True)

    voice = voice / (np.max(np.abs(voice)) + 1e-9) * 0.88

    if pad_level > 0.0:
        b_env, a_env = butter(2, 5.0 / (0.5 * SR), btype="low")
        env = lfilter(b_env, a_env, np.abs(voice))
        env = np.clip(env / (np.percentile(env, 95) + 1e-6), 0.0, 1.0)
        duck = 1.0 - 0.55 * env

        t = np.arange(len(voice)) / SR
        lfo1 = 0.78 + 0.22 * np.sin(TAU * 0.07 * t)
        lfo2 = 0.82 + 0.18 * np.sin(TAU * 0.05 * t + 1.4)
        pad_l = (
            0.55 * np.sin(TAU * 73.42 * t)
            + 0.30 * np.sin(TAU * 110.00 * t + 0.2)
            + 0.16 * np.sin(TAU * 146.83 * t + 0.7)
        ) * pad_level * lfo1
        pad_r = (
            0.55 * np.sin(TAU * 73.42 * t + 0.08)
            + 0.30 * np.sin(TAU * 110.00 * t + 0.5)
            + 0.16 * np.sin(TAU * 146.83 * t + 1.1)
        ) * pad_level * lfo2
        mix = np.vstack([voice + pad_l * duck, voice + pad_r * duck])
    else:
        mix = np.vstack([voice, voice])

    tail_n = min(int(0.30 * SR), mix.shape[1] // 6)
    mix[:, -tail_n:] *= np.linspace(1.0, 0.0, tail_n)
    peak = np.max(np.abs(mix)) + 1e-9
    if peak > 0.94:
        mix = mix / peak * 0.94

    raw_wav = out_wav.with_suffix(".pre_norm.wav")
    sf.write(str(raw_wav), mix.T, SR, subtype="PCM_16")
    apply_two_pass_loudnorm(raw_wav, out_wav, target_i=-14.0, target_tp=-1.5)
    raw_wav.unlink(missing_ok=True)
    return len(voice) / SR


def build_short_subtitles(
    sub_mod,
    selected_shots: list[dict],
    hook_text: str | None = None,
    hook_dur_sec: float = 0.0,
    max_chars: int = 30,
    hard_max: int = 34,
) -> list[dict]:
    """Remap subtitle events onto the concatenated Short timeline (t=0..total_dur)."""
    events: list[dict] = []
    cursor = 0.0

    if hook_text and hook_dur_sec > 0.3:
        cues = sub_mod.split_into_cues(hook_text, max_chars=max_chars, hard_max=hard_max)
        weights = [sub_mod.cue_speech_weight(lines) for lines in cues]
        total_w = sum(weights) or 1.0
        cur = 0.04
        end_w = max(0.3, hook_dur_sec - 0.06)
        for c_idx, (lines, w) in enumerate(zip(cues, weights)):
            c_end = end_w if c_idx == len(cues) - 1 else cur + (end_w - 0.04) * (w / total_w)
            events.append({"shot_id": "hook_intro", "start": round(cur, 3), "end": round(max(cur + 0.2, c_end), 3), "lines": lines})
            cur = c_end
        cursor = hook_dur_sec

    for seq_idx, shot in enumerate(selected_shots):
        orig_start = float(shot["start_sec"])
        orig_end = float(shot["end_sec"])
        seg_dur = max(0.2, orig_end - orig_start)

        raw_text = sub_mod.normalize_ws(shot.get("narration") or shot.get("tts_text") or "")
        if not raw_text:
            cursor += seg_dur
            continue

        speech_dur = shot.get("speech_dur_sec")
        local_start = 0.08 if (seq_idx == 0 and hook_dur_sec == 0 and orig_start <= 0.01) else 0.04
        if speech_dur is not None:
            local_end = min(seg_dur - 0.05, local_start + float(speech_dur) + 0.14)
        else:
            local_end = seg_dur - 0.05

        if local_end <= local_start + 0.25:
            local_start = 0.02
            local_end = max(0.35, seg_dur - 0.02)

        cues = sub_mod.split_into_cues(raw_text, max_chars=max_chars, hard_max=hard_max)
        weights = [sub_mod.cue_speech_weight(lines) for lines in cues]
        total_w = sum(weights) or 1.0
        window = local_end - local_start

        cur = cursor + local_start
        for c_idx, (lines, w) in enumerate(zip(cues, weights)):
            c_end = cursor + local_end if c_idx == len(cues) - 1 else cur + window * (w / total_w)
            events.append(
                {
                    "shot_id": shot["id"],
                    "start": round(cur, 3),
                    "end": round(max(cur + 0.2, c_end), 3),
                    "lines": lines,
                }
            )
            cur = c_end

        cursor += seg_dur

    for i in range(1, len(events)):
        if events[i]["start"] < events[i - 1]["end"]:
            events[i - 1]["end"] = round(max(events[i - 1]["start"] + 0.15, events[i]["start"] - 0.01), 3)

    return events


def write_short_srt(sub_mod, events: list[dict], srt_path: Path) -> None:
    blocks = []
    for idx, ev in enumerate(events, start=1):
        ts = f"{sub_mod.format_srt_time(ev['start'])} --> {sub_mod.format_srt_time(ev['end'])}"
        body = "\n".join(ev["lines"])
        blocks.append(f"{idx}\n{ts}\n{body}")
    srt_path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def write_short_ass(sub_mod, events: list[dict], ass_path: Path, cap_top_y: int = 1222) -> None:
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: ShortsCap,Segoe UI,54,&H00FFFFFF,&H0000FFFF,&H0012161C,&HB812161C,-1,0,0,0,100,100,0.4,0,3,14,0,8,76,76,{cap_top_y},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    rows = []
    for ev in events:
        t0 = sub_mod.format_ass_time(ev["start"])
        t1 = sub_mod.format_ass_time(ev["end"])
        text = r"\N".join(sub_mod.escape_ass_text(line) for line in ev["lines"])
        rows.append(f"Dialogue: 0,{t0},{t1},ShortsCap,,0,0,0,,{text}")

    ass_path.write_text(header + "\n".join(rows) + "\n", encoding="utf-8")


def build_qc_strip(mp4_path: Path, strip_path: Path, duration: float) -> None:
    times = [
        min(0.6, max(0.0, duration * 0.02)),
        duration * 0.30,
        duration * 0.65,
        max(0.5, duration - 1.5),
    ]
    tmp_dir = strip_path.parent / f"_qc_{mp4_path.stem}"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    thumbs: list[tuple[float, Image.Image]] = []

    try:
        for idx, t in enumerate(times):
            out_png = tmp_dir / f"f{idx}.png"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-v", "error",
                    "-ss", f"{t:.3f}",
                    "-i", str(mp4_path),
                    "-frames:v", "1",
                    "-vf", "scale=360:640",
                    str(out_png),
                ],
                check=True,
            )
            thumbs.append((t, Image.open(out_png).convert("RGB")))

        pad = 12
        w, h = 360, 640
        sheet = Image.new("RGB", (w * len(thumbs) + pad * (len(thumbs) + 1), h + 44), (18, 22, 28))
        draw = ImageDraw.Draw(sheet)
        font = ImageFont.load_default()
        for idx, (t, im) in enumerate(thumbs):
            x = pad + idx * (w + pad)
            sheet.paste(im, (x, 10))
            draw.text((x + 8, h + 16), f"t={t:05.2f}s", fill=(232, 190, 110), font=font)
        sheet.save(strip_path, quality=92)
    finally:
        for f in tmp_dir.glob("*.png"):
            f.unlink(missing_ok=True)
        if tmp_dir.exists():
            try:
                tmp_dir.rmdir()
            except OSError:
                pass


def resolve_stage_geometry(item: dict) -> tuple[str, int, int, int, int]:
    aspect = str(item.get("stage_aspect", "16:9")).strip()
    if aspect == "4:3":
        stage_y = int(item.get("stage_y", 475))
        stage_h = int(item.get("stage_h", 810))
    else:
        stage_y = int(item.get("stage_y", 560))
        stage_h = int(item.get("stage_h", 608))
    cap_top_y = stage_y + stage_h + 54
    cta_top = min(1570, stage_y + stage_h + 322)
    return aspect, stage_y, stage_h, cap_top_y, cta_top


def render_single_short(
    sub_mod,
    ep_dir: Path,
    master_mp4: Path,
    sb: dict,
    item: dict,
    shorts_dir: Path,
    overlay_png: Path,
    use_continuous_pad: bool = True,
) -> dict:
    shot_map = {s["id"]: s for s in sb["shots"]}
    selected_shots = []
    for sid in item["shot_ids"]:
        if sid not in shot_map:
            raise KeyError(f"Shot id '{sid}' not found in storyboard")
        selected_shots.append(shot_map[sid])

    slug = item["slug"]
    out_mp4 = shorts_dir / f"{slug}.mp4"
    out_srt = shorts_dir / f"{slug}.srt"
    out_ass = shorts_dir / f"{slug}.ass"
    qc_strip = shorts_dir / f"qc_{slug}_strip.jpg"
    tmp_audio_wav = shorts_dir / f"_tmp_{slug}_audio.wav"

    aspect, stage_y, stage_h, cap_top_y, _cta_top = resolve_stage_geometry(item)

    # Group contiguous shots
    segments: list[tuple[float, float]] = []
    for s in selected_shots:
        s0, s1 = float(s["start_sec"]), float(s["end_sec"])
        if segments and abs(s0 - segments[-1][1]) < 0.05:
            segments[-1] = (segments[-1][0], s1)
        else:
            segments.append((s0, s1))

    # Optional voiced hook intro
    hook_wav_path = (ep_dir / item["hook_wav"]).resolve() if item.get("hook_wav") else None
    hook_dur = 0.0
    if hook_wav_path and hook_wav_path.exists():
        info_h = sf.info(str(hook_wav_path))
        hook_dur = float(info_h.duration) + 0.18

    # 1. Build remapped subtitles
    events = build_short_subtitles(
        sub_mod,
        selected_shots,
        hook_text=item.get("hook_text"),
        hook_dur_sec=hook_dur,
    )
    write_short_srt(sub_mod, events, out_srt)
    write_short_ass(sub_mod, events, out_ass, cap_top_y=cap_top_y)

    # 2. Build loudnormed (-14 LUFS) audio track (preferring unbroken ambient pad over raw narration)
    narration_wav = ep_dir / sb.get("narration_wav", "audio/narration_full.wav")
    if use_continuous_pad and narration_wav.exists():
        build_continuous_short_audio(narration_wav, segments, tmp_audio_wav, hook_wav=hook_wav_path)
        audio_mode = "continuous_pad_loudnorm"
    else:
        # Fallback: slice audio from master MP4 and run two-pass loudnorm
        a_parts = []
        a_concat = []
        for idx, (t0, t1) in enumerate(segments):
            dur = max(0.2, t1 - t0)
            fi = 0.05 if idx > 0 else 0.03
            fo = 0.25 if idx == len(segments) - 1 else 0.05
            fo_st = max(0.0, dur - fo)
            a_parts.append(
                f"[0:a]atrim=start={t0:.3f}:end={t1:.3f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d={fi:.3f},afade=t=out:st={fo_st:.3f}:d={fo:.3f}[a{idx}]"
            )
            a_concat.append(f"[a{idx}]")
        a_parts.append(f"{''.join(a_concat)}concat=n={len(segments)}:v=0:a=1[aout]")
        raw_a = tmp_audio_wav.with_suffix(".raw.wav")
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "warning",
                "-i", str(master_mp4.resolve()),
                "-filter_complex", ";".join(a_parts),
                "-map", "[aout]", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
                str(raw_a),
            ],
            check=True,
        )
        apply_two_pass_loudnorm(raw_a, tmp_audio_wav, target_i=-14.0, target_tp=-1.5)
        raw_a.unlink(missing_ok=True)
        audio_mode = "master_slice_loudnorm"

    # 3. Compose 9:16 video + persistent RGBA overlay + vertical ASS + loudnormed audio
    filter_parts: list[str] = []
    v_concat_inputs: list[str] = []
    seg_offset = 0
    if hook_dur > 0:
        # Hold the opening visual cleanly during the standalone voiced hook
        t0_first = segments[0][0]
        filter_parts.append(
            f"[0:v]trim=start={t0_first:.3f}:end={t0_first + min(hook_dur, 4.0):.3f},"
            f"setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={hook_dur:.3f},"
            f"trim=0:{hook_dur:.3f},setpts=PTS-STARTPTS[vhook]"
        )
        v_concat_inputs.append("[vhook]")
        seg_offset = 1

    for idx, (t0, t1) in enumerate(segments):
        filter_parts.append(f"[0:v]trim=start={t0:.3f}:end={t1:.3f},setpts=PTS-STARTPTS[v{idx}]")
        v_concat_inputs.append(f"[v{idx}]")

    n_v = len(segments) + seg_offset
    filter_parts.append(f"{''.join(v_concat_inputs)}concat=n={n_v}:v=1:a=0[vcat]")
    filter_parts.append("[vcat]split=2[vbg_in][vfg_in]")
    filter_parts.append(
        "[vbg_in]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,gblur=sigma=28,eq=brightness=-0.24:saturation=0.85[vbg]"
    )
    if aspect == "4:3":
        filter_parts.append(
            f"[vfg_in]scale=1080:{stage_h}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop=1080:{stage_h}[vfg]"
        )
    else:
        filter_parts.append(f"[vfg_in]scale=1080:{stage_h}:flags=lanczos[vfg]")

    filter_parts.append(f"[vbg][vfg]overlay=0:{stage_y}[vstage]")
    filter_parts.append("[1:v]format=rgba[vov]")
    filter_parts.append("[vstage][vov]overlay=0:0:shortest=1:format=auto[vbranded]")
    filter_parts.append(f"[vbranded]ass='{out_ass.name}',format=yuv420p[vout]")

    cmd = [
        "ffmpeg", "-y", "-v", "warning",
        "-i", str(master_mp4.resolve()),
        "-loop", "1", "-framerate", "30", "-i", str(overlay_png.resolve()),
        "-i", str(tmp_audio_wav.resolve()),
        "-filter_complex", ";\n".join(filter_parts),
        "-map", "[vout]",
        "-map", "2:a",
        "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "19",
        "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        str(out_mp4.resolve()),
    ]
    print(f"\nRendering {slug} ({len(selected_shots)} shots, aspect={aspect}, audio={audio_mode})...")
    try:
        subprocess.run(cmd, cwd=str(shorts_dir.resolve()), check=True)
    finally:
        tmp_audio_wav.unlink(missing_ok=True)

    # 4. Probe, EBU R128 check & generate QC strip
    info = ffprobe_info(out_mp4)
    fmt = info["format"]
    v_stream = next(s for s in info["streams"] if s["codec_type"] == "video")
    a_stream = next(s for s in info["streams"] if s["codec_type"] == "audio")
    dur = float(fmt["duration"])
    v_dur = float(v_stream.get("duration", dur))
    a_dur = float(a_stream.get("duration", dur))
    sync_diff = abs(v_dur - a_dur)
    size_mb = int(fmt["size"]) / (1024 * 1024)
    lufs, peak = measure_lufs(out_mp4)

    build_qc_strip(out_mp4, qc_strip, dur)

    lufs_ok = lufs is not None and (-16.5 <= lufs <= -12.5)
    passed = (
        v_stream["width"] == 1080
        and v_stream["height"] == 1920
        and dur <= 60.0
        and sync_diff <= 0.10
        and lufs_ok
    )
    result = {
        "slug": slug,
        "title": item["title"],
        "stage_aspect": aspect,
        "audio_mode": audio_mode,
        "mp4": str(out_mp4),
        "srt": str(out_srt),
        "qc_strip": str(qc_strip),
        "duration_sec": round(dur, 2),
        "size_mb": round(size_mb, 2),
        "resolution": f"{v_stream['width']}x{v_stream['height']}",
        "fps": v_stream["r_frame_rate"],
        "sync_diff_sec": round(sync_diff, 3),
        "lufs": lufs,
        "peak_dbfs": peak,
        "subtitle_cues": len(events),
        "shot_count": len(selected_shots),
        "qc_pass": passed,
    }
    print(
        f"  -> {out_mp4.name}: {result['resolution']} | {result['duration_sec']}s | "
        f"{result['size_mb']} MB | I={lufs} LUFS | sync_diff={result['sync_diff_sec']}s | "
        f"cues={result['subtitle_cues']} | QC={'PASS' if passed else 'FAIL'}"
    )
    return result


def main():
    parser = argparse.ArgumentParser(description="Slice 9:16 vertical Shorts with -14 LUFS & continuous ambient pad.")
    parser.add_argument("--episode", required=True, help="Episode directory path")
    parser.add_argument("--config", required=True, help="Shorts plan JSON path")
    parser.add_argument("--storyboard", default="storyboard_cosyvoice.json", help="Storyboard JSON filename inside episode dir")
    parser.add_argument("--master", default="", help="Clean master MP4 filename inside episode/out (auto-detect if omitted)")
    parser.add_argument("--no-continuous-pad", action="store_true", help="Slice audio directly from master MP4 instead of rebuilding unbroken pad")
    args = parser.parse_args()

    ep_dir = Path(args.episode).resolve()
    cfg_path = Path(args.config).resolve()
    sb_path = ep_dir / args.storyboard
    if not sb_path.exists():
        sb_path = ep_dir / "storyboard.json"

    sb = json.loads(sb_path.read_text(encoding="utf-8-sig"))
    plan = json.loads(cfg_path.read_text(encoding="utf-8-sig"))

    master_name = args.master or plan.get("master_mp4") or "final.mp4"
    master_mp4 = ep_dir / "out" / master_name
    if not master_mp4.exists():
        raise FileNotFoundError(f"Clean master MP4 not found: {master_mp4}")

    shorts_dir = ep_dir / "out" / "shorts"
    shorts_dir.mkdir(parents=True, exist_ok=True)
    overlays_dir = shorts_dir / "_overlays"
    overlays_dir.mkdir(parents=True, exist_ok=True)

    overlay_items = []
    for item in plan["shorts"]:
        _aspect, stage_y, stage_h, _cap_y, cta_top = resolve_stage_geometry(item)
        ov_png = overlays_dir / f"{item['slug']}_overlay.png"
        overlay_items.append(
            {
                "slug": item["slug"],
                "overlay_png": str(ov_png),
                "kicker": item["kicker"],
                "title_line1": item["title_line1"],
                "title_line2": item["title_line2"],
                "cta_text": item.get("cta_text", "FULL 18-MIN BREAKDOWN ON BRONZE & JADE"),
                "ep_tag": item.get("ep_tag", "DUJIANGYAN · 256 BC"),
                "stage_y": stage_y,
                "stage_h": stage_h,
                "cta_top": cta_top,
            }
        )

    ov_cfg = overlays_dir / "overlays_manifest.json"
    ov_cfg.write_text(json.dumps(overlay_items, indent=2, ensure_ascii=False), encoding="utf-8")
    node_env = os.environ.copy()
    node_env["NODE_PATH"] = str(REPO_ROOT / ".tools" / "node_modules")
    subprocess.run(
        ["node", str(REPO_ROOT / "pipeline" / "render_shorts_overlay.cjs"), str(ov_cfg)],
        check=True,
        env=node_env,
    )

    sub_mod = load_module("07_subtitles.py", "subtitles_mod")
    summary = []
    for item in plan["shorts"]:
        ov_png = overlays_dir / f"{item['slug']}_overlay.png"
        res = render_single_short(
            sub_mod,
            ep_dir,
            master_mp4,
            sb,
            item,
            shorts_dir,
            ov_png,
            use_continuous_pad=not args.no_continuous_pad,
        )
        summary.append(res)

    report_path = shorts_dir / "shorts_manifest.json"
    report_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nAll {len(summary)} Shorts finished! Manifest: {report_path}")
    if not all(r["qc_pass"] for r in summary):
        sys.exit(1)


if __name__ == "__main__":
    main()
