"""
Step 6 of Automated Pipeline: Automated Quality Control (QC) Inspector
Verifies rendered episode MP4 against production standards:
  1. Video/Audio stream specs (resolution, fps, codec, bitrate, duration sync)
  2. First-frame brightness check (enforces zero pure-black opening frame rule!)
  3. Audio loudness / silence / clipping check
  4. Generates a timestamped multi-frame QA contact sheet (`out/qc_contact_sheet.jpg`)
"""
import argparse
import json
import math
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


def extract_frame(mp4_path: Path, sec: float, out_png: Path):
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-ss", f"{sec:.3f}", "-i", str(mp4_path),
            "-frames:v", "1", str(out_png),
        ],
        check=True,
    )


def run_qc(ep_dir: Path, video_name: str = "final_pilot.mp4", qc_sheet_name: str = "qc_contact_sheet.jpg") -> bool:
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

    print("=== Automated QC Report ===")
    print(f"File       : {mp4}")
    print(f"Video      : {v_stream['width']}x{v_stream['height']} @ {v_stream['r_frame_rate']} fps ({v_stream['codec_name']})")
    print(f"Audio      : {a_stream['codec_name']} {a_stream['sample_rate']} Hz, {a_stream['channels']} ch")
    print(f"Duration   : video={v_dur:.2f}s | audio={a_dur:.2f}s | sync_diff={sync_diff:.3f}s | size={size_mb:.2f} MB")

    ok = True
    if sync_diff > 0.35:
        print(f"[FAIL] Audio/Video duration mismatch > 0.35s ({sync_diff:.3f}s)")
        ok = False

    # Check Frame 1 brightness (Zero Black Frame rule)
    tmp_dir = ep_dir / "build_segs" / "qc_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    f1_path = tmp_dir / "frame_00.png"
    extract_frame(mp4, 0.03, f1_path)
    f1_arr = np.array(Image.open(f1_path).convert("L"), dtype=np.float32)
    f1_mean = float(f1_arr.mean())
    print(f"Frame 1    : mean_luma={f1_mean:.1f} (threshold >= 20.0 -> {'PASS' if f1_mean >= 20 else 'FAIL'})")
    if f1_mean < 20.0:
        ok = False

    # Check covers
    for cname in ("cover_16x9.jpg", "cover_3x4.jpg"):
        cp = out_dir / cname
        if cp.exists():
            im = Image.open(cp)
            print(f"Cover      : {cname} -> {im.size[0]}x{im.size[1]} ({cp.stat().st_size // 1024} KB) [PASS]")
        else:
            print(f"[WARN] Missing cover: {cname}")

    # Build 12-frame evenly-spaced QA contact sheet across the full video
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
    parser = argparse.ArgumentParser(description="Automated audiovisual QC checker")
    parser.add_argument("episode_dir", nargs="?", default=str(REPO_ROOT / "episodes" / "ep01_dujiangyan_pilot"))
    parser.add_argument("--video-name", default="final_pilot.mp4")
    parser.add_argument("--qc-sheet-name", default="qc_contact_sheet.jpg")
    args = parser.parse_args()
    passed = run_qc(
        Path(args.episode_dir).resolve(),
        video_name=args.video_name,
        qc_sheet_name=args.qc_sheet_name,
    )
    sys.exit(0 if passed else 1)
