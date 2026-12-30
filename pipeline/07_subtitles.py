"""
Step 7 of Automated Pipeline: Subtitle Generation (SRT + Styled ASS) & Burn-in
Reads `storyboard.json` (covering ALL shots, including `merged_into_prev: true`) and:
  1. Splits long shot narrations into readable 1-2 line English cues (38-48 chars/line).
  2. Aligns cue timestamps tightly to each shot's real speech window (`start_sec`, `lead_in_sec`, `speech_dur_sec`, `end_sec`).
  3. Exports standard UTF-8 `.srt` for YouTube closed captions (`out/<stem>.srt`).
  4. Generates a layout-aware `.ass` subtitle file that automatically shifts up on `scene_stats`
     (bottom stat pills) and `end_scene` (`end_footer`) shots so UI overlays are NEVER covered.
  5. Burns subtitles into a new MP4 (`out/<stem>_subtitled.mp4`) without overwriting the clean original.
  6. Optionally invokes `pipeline/06_qc_check.py` to validate the subtitled MP4.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent


def normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def format_srt_time(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def format_ass_time(sec: float) -> str:
    cs = max(0, int(round(sec * 100)))
    h, rem = divmod(cs, 360_000)
    m, rem = divmod(rem, 6_000)
    s, cs = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def escape_ass_text(text: str) -> str:
    return (
        text.replace("\\", r"\\")
        .replace("{", r"\{")
        .replace("}", r"\}")
    )


TRAILING_GLUE_WORDS = {
    "a", "an", "the", "of", "to", "in", "on", "at", "by", "for", "from",
    "with", "into", "onto", "and", "or", "but", "his", "her", "its", "their",
    "this", "that", "these", "those", "still",
}


def wrap_two_lines(text: str, max_chars: int = 46, hard_max: int = 48) -> list[str]:
    """Wrap a short subtitle chunk into 1 or 2 visually & linguistically balanced lines."""
    t = normalize_ws(text)
    if len(t) <= max_chars:
        return [t]

    words = t.split(" ")
    if len(words) == 1:
        return [t]

    best_split = None
    best_score = float("inf")
    for i in range(1, len(words)):
        l1 = " ".join(words[:i])
        l2 = " ".join(words[i:])
        over = max(0, len(l1) - hard_max) + max(0, len(l2) - hard_max)
        # Prefer balanced lengths, breaking right after punctuation, and avoiding glue words at line end
        balance = abs(len(l1) - len(l2)) * 0.7
        punct_bonus = -18.0 if l1.endswith((",", ";", ":", "—", ".", "?", "!")) else 0.0
        last_w = words[i - 1].lower().strip("\"'")
        glue_penalty = 16.0 if (last_w in TRAILING_GLUE_WORDS or last_w.endswith("'s")) else 0.0
        orphan_penalty = 20.0 if len(words[i:]) == 1 or len(words[:i]) == 1 else 0.0
        score = over * 200.0 + balance + punct_bonus + glue_penalty + orphan_penalty
        if score < best_score:
            best_score = score
            best_split = (l1, l2)

    if best_split is None:
        return [t]
    return [best_split[0], best_split[1]]


def fits_two_lines(text: str, max_chars: int = 46, hard_max: int = 48) -> bool:
    lines = wrap_two_lines(text, max_chars=max_chars, hard_max=hard_max)
    return len(lines) <= 2 and all(len(line) <= hard_max for line in lines)


def split_clause_in_two(text: str, hard_max: int = 48) -> list[str]:
    """Split an over-long sentence into two natural subtitle cues."""
    t = normalize_ws(text)
    n = len(t)
    mid = n / 2.0

    # 1. Try splitting after strong/medium punctuation near the middle
    candidates: list[tuple[float, str, str]] = []
    for m in re.finditer(r"([:;—]|,\s+)", t):
        pos = m.end()
        left = t[:pos].strip()
        right = t[pos:].strip()
        if len(left) >= 16 and len(right) >= 16:
            # Prefer colon/semicolon/em-dash slightly over comma
            bonus = -10.0 if m.group(0).strip() in (":", ";", "—") else 0.0
            candidates.append((abs(len(left) - mid) + bonus, left, right))

    if candidates:
        candidates.sort(key=lambda x: x[0])
        _, left, right = candidates[0]
        return [left, right]

    # 2. Try splitting before coordinating conjunctions or prepositions near middle
    words = t.split(" ")
    conj_words = {"and", "but", "while", "where", "which", "that", "to", "for", "with", "through", "from", "into"}
    best = None
    best_dist = float("inf")
    for i in range(2, len(words) - 2):
        left = " ".join(words[:i])
        right = " ".join(words[i:])
        if len(left) < 16 or len(right) < 16:
            continue
        w_lower = words[i].lower().strip(",.;:")
        penalty = 0.0 if w_lower in conj_words else 12.0
        dist = abs(len(left) - mid) + penalty
        if dist < best_dist:
            best_dist = dist
            best = (left, right)

    if best:
        return [best[0], best[1]]

    # 3. Fallback midpoint word split
    half = max(1, len(words) // 2)
    return [" ".join(words[:half]), " ".join(words[half:])]


def split_into_cues(text: str, max_chars: int = 46, hard_max: int = 48) -> list[list[str]]:
    """
    Split a shot's full narration into 1..N balanced subtitle cues,
    each having 1 or 2 lines and <= hard_max characters per line.
    """
    clean = normalize_ws(text)
    if not clean:
        return []

    # Step 1: split by sentence boundary (. ? !)
    raw_sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean) if s.strip()]

    # Step 2: merge ultra-short consecutive sentences if they fit nicely on 1-2 lines
    merged: list[str] = []
    for sent in raw_sentences:
        if merged:
            combined = f"{merged[-1]} {sent}"
            if len(merged[-1]) <= 34 and len(combined) <= int(max_chars * 1.55) and fits_two_lines(combined, max_chars, hard_max):
                merged[-1] = combined
                continue
        merged.append(sent)

    # Step 3: recursively split any chunk that cannot fit cleanly in 2 lines <= hard_max
    final_chunks: list[str] = []
    queue = list(merged)
    while queue:
        chunk = queue.pop(0)
        if fits_two_lines(chunk, max_chars=max_chars, hard_max=hard_max):
            final_chunks.append(chunk)
        else:
            parts = split_clause_in_two(chunk, hard_max=hard_max)
            if len(parts) == 2 and parts[0] != chunk and parts[1] != chunk:
                queue = parts + queue
            else:
                final_chunks.append(chunk)

    return [wrap_two_lines(c, max_chars=max_chars, hard_max=hard_max) for c in final_chunks]


def cue_speech_weight(lines: list[str]) -> float:
    text = " ".join(lines)
    alnum = sum(1 for ch in text if ch.isalnum())
    punct_pause = sum(2.5 for ch in text if ch in ".!?") + sum(1.2 for ch in text if ch in ",;:—")
    return max(6.0, float(alnum) + punct_pause)


def select_shot_style(shot: dict) -> str:
    if shot.get("stats_overlay") or shot.get("visual_type") in ("scene_stats", "notepad_card"):
        return "AboveStats"
    if shot.get("end_footer"):
        return "AboveFooter"
    return "Default"


def build_subtitle_events(sb: dict, max_chars: int = 46, hard_max: int = 48) -> list[dict]:
    """Build ordered subtitle events covering every shot in storyboard.json."""
    lead_in_default = float(sb.get("lead_in_sec", 0.25))
    events: list[dict] = []

    for idx, shot in enumerate(sb["shots"]):
        # Prefer canonical English narration spelling over phonetic tts_text
        raw_text = normalize_ws(shot.get("narration") or shot.get("tts_text") or "")
        if not raw_text:
            continue

        start_sec = float(shot["start_sec"])
        end_sec = float(shot["end_sec"])
        speech_dur = shot.get("speech_dur_sec")

        if idx == 0 and start_sec <= 0.01 and speech_dur is not None:
            speech_start = min(end_sec - 0.5, start_sec + lead_in_default)
        else:
            speech_start = start_sec

        if speech_dur is not None:
            # Hold briefly (+0.14s) after speech ends, clamped cleanly inside the shot boundary
            speech_end = min(end_sec - 0.04, speech_start + float(speech_dur) + 0.14)
        else:
            speech_end = end_sec - 0.04

        if speech_end <= speech_start + 0.25:
            speech_start = start_sec
            speech_end = max(start_sec + 0.4, end_sec - 0.02)

        cues = split_into_cues(raw_text, max_chars=max_chars, hard_max=hard_max)
        weights = [cue_speech_weight(lines) for lines in cues]
        total_w = sum(weights) or 1.0
        window = speech_end - speech_start
        style = select_shot_style(shot)

        cur = speech_start
        for c_idx, (lines, w) in enumerate(zip(cues, weights)):
            if c_idx == len(cues) - 1:
                c_end = speech_end
            else:
                c_end = cur + window * (w / total_w)
            events.append(
                {
                    "shot_index": idx,
                    "shot_id": shot["id"],
                    "start": round(cur, 3),
                    "end": round(max(cur + 0.2, c_end), 3),
                    "lines": lines,
                    "style": style,
                }
            )
            cur = c_end

    # Ensure strictly non-overlapping monotonic timestamps across shots
    for i in range(1, len(events)):
        if events[i]["start"] < events[i - 1]["end"]:
            events[i - 1]["end"] = round(max(events[i - 1]["start"] + 0.15, events[i]["start"] - 0.02), 3)

    return events


def write_srt(events: list[dict], srt_path: Path):
    blocks = []
    for idx, ev in enumerate(events, start=1):
        t0 = format_srt_time(ev["start"])
        t1 = format_srt_time(ev["end"])
        body = "\n".join(ev["lines"])
        blocks.append(f"{idx}\n{t0} --> {t1}\n{body}")
    srt_path.parent.mkdir(parents=True, exist_ok=True)
    srt_path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def write_ass(events: list[dict], ass_path: Path, width: int, height: int, font_name: str = "Segoe UI"):
    """
    Generate ASS with semi-transparent dark rounded-feel box (BorderStyle=3)
    and shot-aware vertical margins scaled to video height.
    """
    scale = height / 720.0
    font_size = max(24, int(round(29 * scale)))
    outline = max(6, int(round(8 * scale)))
    margin_lr = max(48, int(round(72 * scale)))
    spacing = round(0.4 * scale, 2)

    # Vertical margins calibrated against render_overlays.cjs & render_yuzui_anim.cjs at 1280x720:
    # - Default: bottom 18px safe zone (stays clear below Yuzui ~80% silt callout at y=630)
    # - AboveFooter: clears end_footer (bottom 26px + ~40px height = 66px -> MarginV 78px)
    # - AboveStats: clears scene_stats bottom-bar (including 2-line wrapped stat pills -> MarginV 146px)
    mv_default = max(16, int(round(18 * scale)))
    mv_footer = max(68, int(round(78 * scale)))
    mv_stats = max(132, int(round(146 * scale)))

    # ASS color format is &HAABBGGRR (AA: 00 opaque .. FF transparent)
    primary = "&H00FFFFFF"       # crisp white text
    secondary = "&H00FFFFFF"
    box_bg = "&H5010151C"        # deep charcoal-navy, ~69% opacity (high readability on both light & dark plates)
    back_shadow = "&H80000000"

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font_name},{font_size},{primary},{secondary},{box_bg},{back_shadow},1,0,0,0,100,100,{spacing},0,3,{outline},0,2,{margin_lr},{margin_lr},{mv_default},1
Style: AboveFooter,{font_name},{font_size},{primary},{secondary},{box_bg},{back_shadow},1,0,0,0,100,100,{spacing},0,3,{outline},0,2,{margin_lr},{margin_lr},{mv_footer},1
Style: AboveStats,{font_name},{font_size},{primary},{secondary},{box_bg},{back_shadow},1,0,0,0,100,100,{spacing},0,3,{outline},0,2,{margin_lr},{margin_lr},{mv_stats},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for ev in events:
        t0 = format_ass_time(ev["start"])
        t1 = format_ass_time(ev["end"])
        text = r"\N".join(escape_ass_text(line) for line in ev["lines"])
        lines.append(f"Dialogue: 0,{t0},{t1},{ev['style']},{ev['shot_id']},0,0,0,,{text}")

    ass_path.parent.mkdir(parents=True, exist_ok=True)
    ass_path.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")


def burn_subtitles(
    in_mp4: Path,
    ass_path: Path,
    out_mp4: Path,
    crf: int = 18,
    preset: str = "medium",
    scale_width: int | None = None,
    scale_height: int | None = None,
    profile: str | None = None,
):
    if in_mp4.resolve() == out_mp4.resolve():
        raise ValueError("Refusing to overwrite original clean MP4; out_mp4 must differ from in_mp4.")

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    # Run FFmpeg with cwd=ass_path.parent and pass bare filename to `ass=` so Windows
    # drive-letter colons and backslashes never break libass filter parsing.
    vf_parts = []
    if scale_width and scale_height:
        vf_parts.append(f"scale={scale_width}:{scale_height}:flags=lanczos")
    vf_parts.append(f"ass={ass_path.name}")
    vf = ",".join(vf_parts)

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-i", str(in_mp4.resolve()),
        "-vf", vf,
        "-c:v", "libx264",
    ]
    if profile:
        cmd += ["-profile:v", profile]
    cmd += [
        "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-movflags", "+faststart",
        str(out_mp4.resolve()),
    ]
    print("RUN:", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, cwd=str(ass_path.parent.resolve()))


def process_subtitles(
    ep_dir: Path,
    video_name: str = "final_cosyvoice.mp4",
    storyboard_name: str = "storyboard.json",
    out_video_name: str | None = None,
    out_srt_name: str | None = None,
    font_name: str = "Segoe UI",
    max_chars: int = 46,
    hard_max: int = 48,
    crf: int = 18,
    preset: str = "medium",
    target_width: int | None = None,
    target_height: int | None = None,
    profile: str | None = None,
    srt_only: bool = False,
    run_qc: bool = False,
    qc_sheet_name: str | None = None,
):
    sb_path = Path(storyboard_name)
    if not sb_path.is_absolute():
        sb_path = ep_dir / sb_path
    if not sb_path.exists():
        raise FileNotFoundError(f"Storyboard not found: {sb_path}")

    sb = json.loads(sb_path.read_text(encoding="utf-8-sig"))
    sb_width = int(sb.get("width", 1280))
    sb_height = int(sb.get("height", 720))
    width = int(target_width) if target_width else sb_width
    height = int(target_height) if target_height else sb_height
    upscaling = (width != sb_width) or (height != sb_height)

    out_dir = ep_dir / "out"
    seg_dir = ep_dir / "build_segs"
    in_mp4 = out_dir / video_name
    stem = Path(video_name).stem

    srt_path = out_dir / (out_srt_name or f"{stem}.srt")
    ass_suffix = f"_{width}x{height}" if upscaling else ""
    ass_path = seg_dir / f"{stem}_subtitles{ass_suffix}.ass"
    out_mp4_name = out_video_name or f"{stem}_subtitled.mp4"
    out_mp4 = out_dir / out_mp4_name

    events = build_subtitle_events(sb, max_chars=max_chars, hard_max=hard_max)
    covered_shots = {ev["shot_id"] for ev in events}
    expected_shots = {s["id"] for s in sb["shots"] if normalize_ws(s.get("narration") or s.get("tts_text") or "")}
    missing = expected_shots - covered_shots
    if missing:
        raise RuntimeError(f"Subtitle generation missed shots: {sorted(missing)}")

    write_srt(events, srt_path)
    write_ass(events, ass_path, width=width, height=height, font_name=font_name)

    max_line_len = max(len(line) for ev in events for line in ev["lines"])
    max_lines = max(len(ev["lines"]) for ev in events)
    print(f"[OK] Generated {len(events)} subtitle cues covering {len(covered_shots)}/{len(sb['shots'])} shots")
    print(f"     canvas={width}x{height} (upscale={upscaling}), max_lines={max_lines}, max_chars_per_line={max_line_len}")
    print(f"     SRT -> {srt_path}")
    print(f"     ASS -> {ass_path}")

    if srt_only:
        return srt_path, None

    if not in_mp4.exists():
        raise FileNotFoundError(f"Input video not found: {in_mp4}")

    burn_subtitles(
        in_mp4,
        ass_path,
        out_mp4,
        crf=crf,
        preset=preset,
        scale_width=width if upscaling else None,
        scale_height=height if upscaling else None,
        profile=profile,
    )
    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"[OK] Burned subtitled video -> {out_mp4} ({size_mb:.2f} MB)")

    if run_qc:
        sheet = qc_sheet_name or f"qc_{Path(out_mp4_name).stem}_contact_sheet.jpg"
        qc_cmd = [
            sys.executable,
            str(REPO_ROOT / "pipeline" / "06_qc_check.py"),
            str(ep_dir),
            "--video-name", out_mp4_name,
            "--qc-sheet-name", sheet,
        ]
        print("RUN:", " ".join(qc_cmd), flush=True)
        subprocess.run(qc_cmd, check=True)

    return srt_path, out_mp4


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate SRT/ASS subtitles from storyboard.json and burn into MP4")
    parser.add_argument("episode_dir", nargs="?", default=str(REPO_ROOT / "episodes" / "ep01_dujiangyan_pilot"))
    parser.add_argument("--video-name", default="final_cosyvoice.mp4", help="Input clean MP4 inside out/")
    parser.add_argument("--storyboard", default="storyboard.json", help="Storyboard JSON filename or path")
    parser.add_argument("--out-video", default=None, help="Output subtitled MP4 filename inside out/ (default: <stem>_subtitled.mp4)")
    parser.add_argument("--out-srt", default=None, help="Output SRT filename inside out/ (default: <stem>.srt)")
    parser.add_argument("--font-name", default="Segoe UI", help="Subtitle font family for ASS burn-in")
    parser.add_argument("--max-chars", type=int, default=46, help="Target max characters per line")
    parser.add_argument("--hard-max", type=int, default=48, help="Hard max characters per line")
    parser.add_argument("--crf", type=int, default=18, help="libx264 CRF quality")
    parser.add_argument("--preset", default="medium", help="libx264 preset")
    parser.add_argument("--target-width", type=int, default=None, help="Optional upscale target width (lanczos + native ASS canvas)")
    parser.add_argument("--target-height", type=int, default=None, help="Optional upscale target height (lanczos + native ASS canvas)")
    parser.add_argument("--profile", default=None, help="Optional H.264 profile (e.g. high)")
    parser.add_argument("--srt-only", action="store_true", help="Only export SRT and ASS without burning video")
    parser.add_argument("--run-qc", action="store_true", help="Run 06_qc_check.py on the subtitled MP4")
    parser.add_argument("--qc-sheet-name", default=None, help="Custom QC contact sheet filename inside out/")
    args = parser.parse_args()

    process_subtitles(
        Path(args.episode_dir).resolve(),
        video_name=args.video_name,
        storyboard_name=args.storyboard,
        out_video_name=args.out_video,
        out_srt_name=args.out_srt,
        font_name=args.font_name,
        max_chars=args.max_chars,
        hard_max=args.hard_max,
        crf=args.crf,
        preset=args.preset,
        target_width=args.target_width,
        target_height=args.target_height,
        profile=args.profile,
        srt_only=args.srt_only,
        run_qc=args.run_qc,
        qc_sheet_name=args.qc_sheet_name,
    )
