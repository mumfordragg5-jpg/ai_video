"""
Step 5 of Automated Pipeline: Render Overlays / Continuous Animations + Assemble Final H.264 MP4
Fully portable across machines (zero hardcoded drive letters):
  1. Calls `pipeline/render_overlays.cjs` (Playwright) to bake zero-typo title card, badges, stats, and 16:9 + 3:4 covers.
  2. Executes any custom continuous animation scripts referenced via `custom_anim_script` in storyboard.json.
  3. Builds per-shot segments (2D plates + embedded 3D video_clip segments time-fitted cleanly).
  4. Concatenates video segments and muxes `audio/master_mix.wav` into `out/final_pilot.mp4` (or `out/final.mp4`).
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent


def run(cmd, env=None):
    print("RUN:", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, check=True, env=env)


def resolve_path(p_str: str, ep_dir: Path) -> Path:
    p = Path(p_str)
    if p.is_absolute():
        return p
    cand_ep = ep_dir / p
    if cand_ep.exists():
        return cand_ep
    return REPO_ROOT / p


def build_kenburns_filter(shot_idx: int, w: int, h: int, fps: int, dur: float) -> str:
    """
    Smooth, subtle alternating documentary Ken Burns motion (max 5.5% travel)
    with 1.5x supersampling prior to zoompan to eliminate integer subpixel jitter.
    Alternates: 0=slow zoom-in, 1=gentle pan-right, 2=slow zoom-out, 3=gentle pan-left.
    """
    frames = max(1, int(round(dur * fps)))
    denom = max(1, frames - 1)
    ss_w = int(round(w * 1.5))
    ss_h = int(round(h * 1.5))
    mode = shot_idx % 4

    if mode == 0:
        # Subtle slow push-in (1.00 -> 1.055)
        z = f"1.0+0.055*on/{denom}"
        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"
    elif mode == 1:
        # Subtle pan left -> right at fixed 1.055x zoom
        z = "1.055"
        x = f"(iw-iw/zoom)*on/{denom}"
        y = "ih/2-(ih/zoom/2)"
    elif mode == 2:
        # Subtle slow pull-out (1.055 -> 1.00)
        z = f"1.055-0.055*on/{denom}"
        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"
    else:
        # Subtle pan right -> left at fixed 1.055x zoom
        z = "1.055"
        x = f"(iw-iw/zoom)*(1-on/{denom})"
        y = "ih/2-(ih/zoom/2)"

    return (
        f"scale={ss_w}:{ss_h}:flags=lanczos,"
        f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={w}x{h}:fps={fps},"
        f"format=yuv420p"
    )


def assemble(ep_dir: Path, out_name: str = "final_pilot.mp4", motion: str = "kenburns"):
    sb = json.loads((ep_dir / "storyboard.json").read_text(encoding="utf-8-sig"))
    fps = int(sb["fps"])
    w, h = int(sb["width"]), int(sb["height"])

    env = os.environ.copy()
    env["NODE_PATH"] = str(REPO_ROOT / ".tools" / "node_modules")

    # 1. Render all HTML/CSS overlay plates + covers via Playwright
    run(["node", str(REPO_ROOT / "pipeline" / "render_overlays.cjs"), str(ep_dir)], env=env)

    plates_dir = ep_dir / "rendered_plates"
    seg_dir = ep_dir / "build_segs"
    out_dir = ep_dir / "out"
    seg_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    concat_lines = []
    for i, shot in enumerate(sb["shots"]):
        sid = shot["id"]
        dur = float(shot["duration_sec"])
        seg_mp4 = seg_dir / f"{i:02d}_{sid}.mp4"

        if shot.get("merged_into_prev"):
            # Covered seamlessly by the previous shot's continuous animation script
            continue

        if shot.get("custom_anim_script"):
            script_path = resolve_path(shot["custom_anim_script"], ep_dir)
            anim_mp4 = seg_dir / f"{i:02d}_{sid}_anim.mp4"
            run(["node", str(script_path), str(ep_dir), str(anim_mp4)], env=env)
            concat_lines.append(f"file '{anim_mp4.as_posix()}'")
            continue

        if shot["visual_type"] == "video_clip":
            src = resolve_path(shot["video_source"], ep_dir)
            assert src.exists(), f"Missing video_source clip: {src}"
            c0 = float(shot.get("clip_start_sec", 0.0))
            c1 = float(shot.get("clip_end_sec", c0 + dur))
            src_dur = max(0.5, c1 - c0)
            pts_factor = dur / src_dur
            vf = (
                f"trim=start={c0}:end={c1},setpts=(PTS-STARTPTS)*{pts_factor:.6f},"
                f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
                f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,fps={fps},format=yuv420p,"
                f"fade=t=in:st=0:d=0.25"
            )
            run([
                "ffmpeg", "-y", "-v", "error",
                "-i", str(src),
                "-vf", vf,
                "-an", "-t", f"{dur:.3f}",
                "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                "-r", str(fps), "-pix_fmt", "yuv420p",
                str(seg_mp4),
            ])
        else:
            plate_png = plates_dir / f"{i:02d}_{sid}.png"
            assert plate_png.exists(), f"Missing rendered plate: {plate_png}"
            has_locked_ui = bool(
                shot.get("badge")
                or shot.get("title_overlay")
                or shot.get("stats_overlay")
                or shot.get("end_footer")
                or shot.get("diagram_labels")
            )
            use_kb = (
                motion == "kenburns"
                and shot.get("visual_type") == "scene"
                and not has_locked_ui
                and shot.get("motion", "auto") != "static"
            )
            if use_kb:
                vf_parts = [build_kenburns_filter(i, w, h, fps, dur)]
            else:
                vf_parts = [f"scale={w}:{h}:flags=lanczos", f"fps={fps}", "format=yuv420p"]

            # Gentle 0.25s chapter fade-in (NEVER on shot 0 so Frame 1 stays full brightness!)
            if i > 0 and (shot.get("music_cue") or shot.get("badge")):
                vf_parts.append("fade=t=in:st=0:d=0.25")
            if i == len(sb["shots"]) - 1:
                vf_parts.append(f"fade=t=out:st={max(0.1, dur - 0.45):.3f}:d=0.45")
            vf = ",".join(vf_parts)

            if use_kb:
                # Single-frame image input driven cleanly by zoompan's exact frame count
                run([
                    "ffmpeg", "-y", "-v", "error",
                    "-i", str(plate_png),
                    "-vf", vf,
                    "-t", f"{dur:.3f}",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                    "-r", str(fps), "-pix_fmt", "yuv420p",
                    str(seg_mp4),
                ])
            else:
                run([
                    "ffmpeg", "-y", "-v", "error",
                    "-loop", "1", "-framerate", str(fps),
                    "-i", str(plate_png),
                    "-vf", vf,
                    "-t", f"{dur:.3f}",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                    "-r", str(fps), "-pix_fmt", "yuv420p",
                    str(seg_mp4),
                ])

        concat_lines.append(f"file '{seg_mp4.as_posix()}'")

    concat_txt = seg_dir / "concat.txt"
    concat_txt.write_text("\n".join(concat_lines), encoding="utf-8")

    silent_mp4 = seg_dir / "video_silent.mp4"
    run([
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c", "copy",
        str(silent_mp4),
    ])

    master_wav = ep_dir / "audio" / "master_mix.wav"
    final_mp4 = out_dir / out_name
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(silent_mp4),
        "-i", str(master_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
        "-shortest", "-movflags", "+faststart",
        str(final_mp4),
    ])

    print(f"\nASSEMBLED FINAL VIDEO: {final_mp4}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Render overlays & assemble episode MP4")
    parser.add_argument("episode_dir", nargs="?", default=str(REPO_ROOT / "episodes" / "ep01_dujiangyan_pilot"))
    parser.add_argument("--out-name", default="final_pilot.mp4", help="Output MP4 filename inside out/")
    parser.add_argument("--motion", choices=["kenburns", "static"], default="kenburns", help="Subtle Ken Burns motion on pure scene shots (default: kenburns)")
    args = parser.parse_args()
    assemble(Path(args.episode_dir).resolve(), out_name=args.out_name, motion=args.motion)
