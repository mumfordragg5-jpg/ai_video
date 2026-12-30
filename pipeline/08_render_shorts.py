"""
Step 8 of Automated Pipeline: Vertical 9:16 (1080x1920) YouTube Shorts / TikTok Slicer
Slices selected high-retention shot sequences from a finished clean master MP4 using exact
storyboard timestamps, wraps them into a broadcast-grade 9:16 vertical stage:
  - Blurred, color-matched ambient 9:16 background (zero black bars)
  - Full-width uncropped 16:9 hero stage centered at y=560..1168 (preserves protagonist & 3-col stats!)
  - Crisp Playwright RGBA top hook banner + bronze borders + bottom funnel CTA pill
  - Remapped high-impact vertical ASS captions (placed cleanly below the 16:9 stage) + matching SRT
  - Smooth 0.06s segment audio cross-fades to eliminate edit clicks/pops
  - Automated ffprobe verification + 4-frame visual QC strip per Short

Usage:
  python pipeline/08_render_shorts.py --episode episodes/ep01_dujiangyan_full \
      --config episodes/ep01_dujiangyan_full/shorts_plan.json
"""
import argparse
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


REPO_ROOT = Path(__file__).resolve().parent.parent


def load_subtitles_module():
    sub_path = Path(__file__).resolve().parent / "07_subtitles.py"
    spec = importlib.util.spec_from_file_location("subtitles_mod", sub_path)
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


def build_short_subtitles(
    sub_mod,
    selected_shots: list[dict],
    default_lead_in: float,
    max_chars: int = 30,
    hard_max: int = 34,
) -> list[dict]:
    """Remap subtitle events onto the concatenated Short timeline (t=0..total_dur)."""
    events: list[dict] = []
    cursor = 0.0

    for seq_idx, shot in enumerate(selected_shots):
        orig_start = float(shot["start_sec"])
        orig_end = float(shot["end_sec"])
        seg_dur = max(0.2, orig_end - orig_start)

        raw_text = sub_mod.normalize_ws(shot.get("narration") or shot.get("tts_text") or "")
        if not raw_text:
            cursor += seg_dur
            continue

        speech_dur = shot.get("speech_dur_sec")
        local_start = 0.08 if (seq_idx == 0 and orig_start <= 0.01) else 0.04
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
            if c_idx == len(cues) - 1:
                c_end = cursor + local_end
            else:
                c_end = cur + window * (w / total_w)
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

    # Enforce strict monotonic non-overlapping cue times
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


def write_short_ass(sub_mod, events: list[dict], ass_path: Path) -> None:
    """
    Place crisp vertical captions cleanly at y=1215..1430 (between 16:9 stage bottom y=1168
    and CTA pill y=1495), avoiding right-side TikTok/Shorts UI buttons via generous margins.
    Alignment=8 (top-center) with MarginV=1222 anchors the first line reliably right under the video frame.
    """
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: ShortsCap,Segoe UI,54,&H00FFFFFF,&H0000FFFF,&H0012161C,&HB812161C,-1,0,0,0,100,100,0.4,0,3,14,0,8,76,76,1222,1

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


def render_single_short(
    sub_mod,
    master_mp4: Path,
    sb: dict,
    item: dict,
    shorts_dir: Path,
    overlay_png: Path,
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

    # 1. Build remapped subtitles
    events = build_short_subtitles(
        sub_mod,
        selected_shots,
        default_lead_in=float(sb.get("lead_in_sec", 0.25)),
    )
    write_short_srt(sub_mod, events, out_srt)
    write_short_ass(sub_mod, events, out_ass)

    # 2. Group contiguous shots to avoid redundant re-cuts while keeping micro audio fades at jumps
    segments: list[tuple[float, float]] = []
    for s in selected_shots:
        s0, s1 = float(s["start_sec"]), float(s["end_sec"])
        if segments and abs(s0 - segments[-1][1]) < 0.05:
            segments[-1] = (segments[-1][0], s1)
        else:
            segments.append((s0, s1))

    # 3. Build single-pass FFmpeg filter_complex:
    #    Input 0: master clean MP4
    #    Input 1: 1080x1920 RGBA Playwright overlay PNG
    stage_y = int(item.get("stage_y", 560))
    filter_parts: list[str] = []
    concat_inputs: list[str] = []

    for idx, (t0, t1) in enumerate(segments):
        dur = max(0.2, t1 - t0)
        fade_in = 0.05 if idx > 0 else 0.03
        fade_out = 0.25 if idx == len(segments) - 1 else 0.05
        fade_out_st = max(0.0, dur - fade_out)

        filter_parts.append(
            f"[0:v]trim=start={t0:.3f}:end={t1:.3f},setpts=PTS-STARTPTS[v{idx}]"
        )
        filter_parts.append(
            f"[0:a]atrim=start={t0:.3f}:end={t1:.3f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:st=0:d={fade_in:.3f},afade=t=out:st={fade_out_st:.3f}:d={fade_out:.3f}[a{idx}]"
        )
        concat_inputs.append(f"[v{idx}][a{idx}]")

    n_seg = len(segments)
    filter_parts.append(
        f"{''.join(concat_inputs)}concat=n={n_seg}:v=1:a=1[vcat][acat]"
    )
    filter_parts.append("[vcat]split=2[vbg_in][vfg_in]")
    filter_parts.append(
        "[vbg_in]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,gblur=sigma=28,eq=brightness=-0.24:saturation=0.85[vbg]"
    )
    filter_parts.append("[vfg_in]scale=1080:608:flags=lanczos[vfg]")
    filter_parts.append(f"[vbg][vfg]overlay=0:{stage_y}[vstage]")
    filter_parts.append("[1:v]format=rgba[vov]")
    filter_parts.append("[vstage][vov]overlay=0:0:shortest=1:format=auto[vbranded]")
    filter_parts.append(f"[vbranded]ass='{out_ass.name}',format=yuv420p[vout]")

    filter_complex = ";\n".join(filter_parts)

    cmd = [
        "ffmpeg", "-y", "-v", "warning",
        "-i", str(master_mp4.resolve()),
        "-loop", "1", "-framerate", "30", "-i", str(overlay_png.resolve()),
        "-filter_complex", filter_complex,
        "-map", "[vout]",
        "-map", "[acat]",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "19",
        "-pix_fmt", "yuv420p",
        "-r", "30",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "44100",
        "-ac", "2",
        "-movflags", "+faststart",
        str(out_mp4.resolve()),
    ]
    print(f"\nRendering {slug} ({len(selected_shots)} shots, {n_seg} contiguous segments)...")
    subprocess.run(cmd, cwd=str(shorts_dir.resolve()), check=True)

    # 4. Probe & generate QC strip
    info = ffprobe_info(out_mp4)
    fmt = info["format"]
    v_stream = next(s for s in info["streams"] if s["codec_type"] == "video")
    a_stream = next(s for s in info["streams"] if s["codec_type"] == "audio")
    dur = float(fmt["duration"])
    v_dur = float(v_stream.get("duration", dur))
    a_dur = float(a_stream.get("duration", dur))
    sync_diff = abs(v_dur - a_dur)
    size_mb = int(fmt["size"]) / (1024 * 1024)

    build_qc_strip(out_mp4, qc_strip, dur)

    passed = (
        v_stream["width"] == 1080
        and v_stream["height"] == 1920
        and dur <= 60.0
        and sync_diff <= 0.10
    )
    result = {
        "slug": slug,
        "title": item["title"],
        "mp4": str(out_mp4),
        "srt": str(out_srt),
        "qc_strip": str(qc_strip),
        "duration_sec": round(dur, 2),
        "size_mb": round(size_mb, 2),
        "resolution": f"{v_stream['width']}x{v_stream['height']}",
        "fps": v_stream["r_frame_rate"],
        "sync_diff_sec": round(sync_diff, 3),
        "subtitle_cues": len(events),
        "shot_count": len(selected_shots),
        "qc_pass": passed,
    }
    print(
        f"  -> {out_mp4.name}: {result['resolution']} | {result['duration_sec']}s | "
        f"{result['size_mb']} MB | sync_diff={result['sync_diff_sec']}s | "
        f"cues={result['subtitle_cues']} | QC={'PASS' if passed else 'FAIL'}"
    )
    return result


def main():
    parser = argparse.ArgumentParser(description="Slice 9:16 vertical Shorts from clean master MP4.")
    parser.add_argument("--episode", required=True, help="Episode directory path")
    parser.add_argument("--config", required=True, help="Shorts plan JSON path")
    parser.add_argument("--storyboard", default="storyboard_cosyvoice.json", help="Storyboard JSON filename inside episode dir")
    parser.add_argument("--master", default="", help="Clean master MP4 filename inside episode/out (auto-detect if omitted)")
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

    # 1. Render all transparent Playwright 1080x1920 overlays in one browser session
    overlay_items = []
    for item in plan["shorts"]:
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
                "stage_y": item.get("stage_y", 560),
                "stage_h": item.get("stage_h", 608),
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

    # 2. Slice & render each Short
    sub_mod = load_subtitles_module()
    summary = []
    for item in plan["shorts"]:
        ov_png = overlays_dir / f"{item['slug']}_overlay.png"
        res = render_single_short(sub_mod, master_mp4, sb, item, shorts_dir, ov_png)
        summary.append(res)

    report_path = shorts_dir / "shorts_manifest.json"
    report_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nAll {len(summary)} Shorts finished! Manifest: {report_path}")
    if not all(r["qc_pass"] for r in summary):
        sys.exit(1)


if __name__ == "__main__":
    main()
