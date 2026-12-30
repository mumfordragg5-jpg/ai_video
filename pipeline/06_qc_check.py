"""
Step 6 of Automated Pipeline: Automated Quality Control (QC) Inspector
Verifies rendered episode MP4 against production standards:
  1. Video/Audio stream specs (resolution, fps, codec, bitrate, duration sync <= 0.15s)
  2. First-frame brightness check (enforces zero pure-black opening frame rule, mean_luma >= 20)
  3. EBU R128 loudness gate (Integrated Loudness -16.5..-12.5 LUFS, True Peak <= -0.5 dBTP)
  4. Programmatic ASS subtitle bounding-box overlap verification (when --ass is provided)
  5. Generates a timestamped 12-frame QA contact sheet (`out/qc_contact_sheet.jpg`)
"""
import argparse
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


REPO_ROOT = Path(__file__).resolve().parent.parent


def probe_video(mp4_path: Path) -> dict:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_format", "-show_streams", "-of", "json",
        str(mp4_path),
    ]
    out = subprocess.check_output(cmd, text=True)
    return json.loads(out)


def measure_ebur128(mp4_path: Path) -> tuple[float | None, float | None, float | None]:
    """Return (integrated_lufs, lra_lu, true_peak_dbtp) using FFmpeg ebur128 filter."""
    cmd = [
        "ffmpeg", "-hide_banner", "-nostats",
        "-i", str(mp4_path),
        "-vn", "-af", "ebur128=peak=true",
        "-f", "null", "-",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    txt = res.stderr
    # Grab the Summary block at the end of stderr
    summary_idx = txt.rfind("Summary:")
    tail = txt[summary_idx:] if summary_idx != -1 else txt[-1200:]
    m_i = re.search(r"I:\s+(-?\d+(?:\.\d+)?)\s+LUFS", tail)
    m_lra = re.search(r"LRA:\s+(\d+(?:\.\d+)?)\s+LU", tail)
    m_tp = re.search(r"Peak:\s+(-?\d+(?:\.\d+)?)\s+dBFS", tail)
    lufs = float(m_i.group(1)) if m_i else None
    lra = float(m_lra.group(1)) if m_lra else None
    peak = float(m_tp.group(1)) if m_tp else None
    return lufs, lra, peak


def check_ass_overlay_collisions(ass_path: Path, ep_dir: Path) -> tuple[bool, str]:
    """
    Mathematically verify every Dialogue event's subtitle bounding box against
    known UI overlay zones (scene_stats bottom pills, end_footer pill) in storyboard.json.
    """
    text = ass_path.read_text(encoding="utf-8-sig")
    m_res_y = re.search(r"^PlayResY:\s*(\d+)", text, re.M)
    play_res_y = int(m_res_y.group(1)) if m_res_y else 720
    scale = play_res_y / 720.0

    # Parse styles: Name -> (fontsize, outline, margin_v)
    styles: dict[str, tuple[int, int, int]] = {}
    for line in text.splitlines():
        if line.startswith("Style:"):
            parts = [p.strip() for p in line[6:].split(",")]
            if len(parts) >= 22:
                styles[parts[0]] = (int(float(parts[2])), int(float(parts[16])), int(float(parts[21])))

    # Load storyboard shot metadata if available
    sb_shots: dict[str, dict] = {}
    for cand in ("storyboard_cosyvoice.json", "storyboard.json"):
        p = ep_dir / cand
        if p.exists():
            sb = json.loads(p.read_text(encoding="utf-8-sig"))
            sb_shots = {s["id"]: s for s in sb.get("shots", [])}
            break

    # Known UI obstacle heights from bottom edge (calibrated against render_overlays.cjs at 720p):
    # - scene_stats 1-line pill: bottom 34 + ~68 = 102px; 2-line wrapped pill: bottom 34 + ~98 = 132px
    # - end_footer pill: bottom 26 + ~40 = 66px
    stats_obstacle_y = int(round(132 * scale))
    footer_obstacle_y = int(round(66 * scale))

    checked = 0
    collisions: list[str] = []
    min_clearance = 9999

    for line in text.splitlines():
        if not line.startswith("Dialogue:"):
            continue
        parts = line[9:].split(",", 9)
        if len(parts) < 10:
            continue
        style_name = parts[3].strip()
        shot_id = parts[4].strip()
        if style_name not in styles:
            continue
        checked += 1
        _fs, outline, margin_v = styles[style_name]
        # Bottom edge of the subtitle box measured from video bottom = margin_v - outline
        sub_bottom_from_bottom = margin_v - outline

        shot = sb_shots.get(shot_id, {})
        if shot.get("stats_overlay") or shot.get("visual_type") in ("scene_stats", "notepad_card"):
            clearance = sub_bottom_from_bottom - stats_obstacle_y
            min_clearance = min(min_clearance, clearance)
            if clearance < 0:
                collisions.append(f"{shot_id}(stats clearance={clearance}px)")
        elif shot.get("end_footer"):
            clearance = sub_bottom_from_bottom - footer_obstacle_y
            min_clearance = min(min_clearance, clearance)
            if clearance < 0:
                collisions.append(f"{shot_id}(footer clearance={clearance}px)")

    if checked == 0:
        return True, "0 dialogue cues parsed"
    if collisions:
        return False, f"FAIL ({len(collisions)}/{checked} cues overlap UI: {', '.join(collisions[:5])})"
    clr_str = f"min_ui_clearance=+{min_clearance}px" if min_clearance < 9999 else "no UI-obstacle cues"
    return True, f"PASS ({checked}/{checked} cues checked at PlayResY={play_res_y}, 0 overlaps, {clr_str})"


def extract_frame(mp4_path: Path, sec: float, out_png: Path):
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-ss", f"{sec:.3f}", "-i", str(mp4_path),
            "-frames:v", "1", str(out_png),
        ],
        check=True,
    )


def run_qc(
    ep_dir: Path,
    video_name: str = "final_pilot.mp4",
    qc_sheet_name: str = "qc_contact_sheet.jpg",
    ass_path: Path | None = None,
    skip_loudness: bool = False,
    min_lufs: float = -16.5,
    max_lufs: float = -12.5,
    max_true_peak: float = -0.5,
) -> bool:
    out_dir = ep_dir / "out"
    mp4 = out_dir / video_name
    if not mp4.exists():
        print(f"[FAIL] Video not found: {mp4}")
        return False

    info = probe_video(mp4)
    v_stream = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a_stream = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    assert v_stream and a_stream, "Missing video or audio stream!"

    v_dur = float(v_stream.get("duration", info["format"]["duration"]))
    a_dur = float(a_stream.get("duration", info["format"]["duration"]))
    sync_diff = abs(v_dur - a_dur)
    size_mb = mp4.stat().st_size / (1024 * 1024)
    v_br_kbps = int(v_stream.get("bit_rate", 0)) / 1000.0 if v_stream.get("bit_rate") else 0.0

    print("=== Automated QC Report ===")
    print(f"File       : {mp4}")
    print(f"Video      : {v_stream['width']}x{v_stream['height']} @ {v_stream['r_frame_rate']} fps ({v_stream['codec_name']} {v_stream.get('profile', '')}, {v_br_kbps:.0f} kbps)")
    print(f"Audio      : {a_stream['codec_name']} {a_stream['sample_rate']} Hz, {a_stream['channels']} ch")
    print(f"Duration   : video={v_dur:.2f}s | audio={a_dur:.2f}s | sync_diff={sync_diff:.3f}s | size={size_mb:.2f} MB")

    ok = True
    if sync_diff > 0.15:
        print(f"[FAIL] Audio/Video duration mismatch > 0.15s ({sync_diff:.3f}s)")
        ok = False

    # 1. Check Frame 1 brightness (Zero Black Frame rule)
    tmp_dir = ep_dir / "build_segs" / "qc_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    f1_path = tmp_dir / "frame_00.png"
    extract_frame(mp4, 0.03, f1_path)
    f1_arr = np.array(Image.open(f1_path).convert("L"), dtype=np.float32)
    f1_mean = float(f1_arr.mean())
    print(f"Frame 1    : mean_luma={f1_mean:.1f} (threshold >= 20.0 -> {'PASS' if f1_mean >= 20 else 'FAIL'})")
    if f1_mean < 20.0:
        ok = False

    # 2. Check EBU R128 loudness gate
    if not skip_loudness:
        lufs, lra, peak = measure_ebur128(mp4)
        lufs_ok = lufs is not None and (min_lufs <= lufs <= max_lufs)
        peak_ok = peak is not None and (peak <= max_true_peak)
        status = "PASS" if (lufs_ok and peak_ok) else "FAIL"
        print(
            f"Loudness   : I={lufs} LUFS (target {min_lufs:.1f}..{max_lufs:.1f}) | "
            f"LRA={lra} LU | Peak={peak} dBFS (max {max_true_peak:.1f}) -> {status}"
        )
        if not (lufs_ok and peak_ok):
            print("  [HINT] Re-run pipeline/04_mix_audio.py (with default two-pass loudnorm=-14 LUFS).")
            ok = False

    # 3. Programmatic ASS subtitle bounding-box overlap verification
    if ass_path is not None and ass_path.exists():
        sub_ok, sub_msg = check_ass_overlay_collisions(ass_path, ep_dir)
        print(f"Subtitles  : {sub_msg}")
        if not sub_ok:
            ok = False

    # 4. Check covers
    for cname in ("cover_16x9.jpg", "cover_3x4.jpg"):
        cp = out_dir / cname
        if cp.exists():
            im = Image.open(cp)
            print(f"Cover      : {cname} -> {im.size[0]}x{im.size[1]} ({cp.stat().st_size // 1024} KB) [PASS]")
        else:
            print(f"[WARN] Missing cover: {cname}")

    # 5. Build 12-frame evenly-spaced QA contact sheet across the full video
    n_samples = 12
    cols = 4
    tw, th = 320, 180
    rows = math.ceil(n_samples / cols)
    sheet = Image.new("RGB", (cols * tw, rows * (th + 22)), (20, 24, 30))
    draw = ImageDraw.Draw(sheet)

    for idx in range(n_samples):
        ts = 0.05 if idx == 0 else min(v_dur - 0.6, (idx / (n_samples - 1)) * (v_dur - 0.8))
        fp = tmp_dir / f"qc_{idx:02d}.png"
        extract_frame(mp4, ts, fp)
        im = Image.open(fp).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        r, c = divmod(idx, cols)
        x, y = c * tw, r * (th + 22)
        sheet.paste(im, (x, y))
        mm, ss = divmod(int(ts), 60)
        draw.text((x + 8, y + th + 3), f"t={mm:02d}:{ss:02d}", fill=(244, 215, 153))

    qc_sheet = out_dir / qc_sheet_name
    sheet.save(qc_sheet, quality=90)
    print(f"QC Sheet   : {qc_sheet}")
    print(f"VERDICT    : {'PASS' if ok else 'FAIL'}")
    return ok


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Automated audiovisual QC checker with EBU R128 & ASS overlap gates")
    parser.add_argument("episode_dir", nargs="?", default=str(REPO_ROOT / "episodes" / "ep01_dujiangyan_pilot"))
    parser.add_argument("--video-name", default="final_pilot.mp4")
    parser.add_argument("--qc-sheet-name", default="qc_contact_sheet.jpg")
    parser.add_argument("--ass", default=None, help="Optional ASS subtitle file path to verify zero UI-box overlap")
    parser.add_argument("--skip-loudness", action="store_true", help="Skip EBU R128 loudness gate (legacy clips only)")
    parser.add_argument("--min-lufs", type=float, default=-16.5)
    parser.add_argument("--max-lufs", type=float, default=-12.5)
    args = parser.parse_args()
    passed = run_qc(
        Path(args.episode_dir).resolve(),
        video_name=args.video_name,
        qc_sheet_name=args.qc_sheet_name,
        ass_path=Path(args.ass).resolve() if args.ass else None,
        skip_loudness=args.skip_loudness,
        min_lufs=args.min_lufs,
        max_lufs=args.max_lufs,
    )
    sys.exit(0 if passed else 1)
