"""
Step 2 of Automated Pipeline: Multi-Reference Batch Image Generator & Contact Sheet Builder
Generates consistent 2D hand-drawn storyboard plates using:
  - Phase 1: Master location plates (`masters/*.jpg`) + shared character sheet (`assets_shared/character/protagonist_ref.jpg`)
  - Phase 2: Per-shot multi-reference image editing (passes [character_ref + master_plate + shot prompt])
Supports 3 pluggable backends:
  1. `--backend gemini`   (Gemini Nano Banana / gemini-2.5-flash-image via GEMINI_API_KEY)
  2. `--backend openai`   (OpenAI gpt-image-1 image edit endpoint via OPENAI_API_KEY)
  3. `--backend comfyui`  (Local RTX 5060 Ti ComfyUI :8188 Flux Kontext workflow)
Includes resume-on-skip, `--shots` targeted regeneration, and automatic QA contact sheet output.
"""
import argparse
import base64
import json
import math
import os
import time
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image, ImageDraw


REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_STYLE_PROMPT = (
    "Clean 2D flat hand-drawn storybook illustration, 16:9 widescreen, uniform crisp black ink outlines, "
    "muted earthy flat cel-shading (warm parchment, slate grey, river teal, ochre clay), "
    "matching The Shelter Log YouTube explainer aesthetic. Zero 3D gloss, zero text, zero watermarks."
)


def encode_b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


def generate_gemini(prompt: str, ref_paths: list[Path], out_path: Path, model: str = "gemini-2.5-flash-image"):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY environment variable.")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    parts = [{"text": f"{DEFAULT_STYLE_PROMPT}\n\nScene instruction:\n{prompt}"}]
    for rp in ref_paths:
        if rp.exists():
            mime = "image/png" if rp.suffix.lower() == ".png" else "image/jpeg"
            parts.append({"inlineData": {"mimeType": mime, "data": encode_b64(rp)}})

    payload = {
        "contents": [{"parts": parts}],
        "generationConfig": {"responseModalities": ["IMAGE"]},
    }
    proxies = None
    p = os.environ.get("AI_VIDEO_PROXY") or os.environ.get("HTTPS_PROXY")
    if p:
        proxies = {"http": p, "https": p}
    resp = requests.post(url, json=payload, proxies=proxies, timeout=120)
    resp.raise_for_status()
    data = resp.json()
    for cand in data.get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                img = Image.open(BytesIO(base64.b64decode(inline["data"]))).convert("RGB")
                img.save(out_path, quality=94)
                return
    raise RuntimeError(f"Gemini returned no image for {out_path.name}: {str(data)[:300]}")


def generate_openai(prompt: str, ref_paths: list[Path], out_path: Path, model: str = "gpt-image-1"):
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing OPENAI_API_KEY environment variable.")
    headers = {"Authorization": f"Bearer {api_key}"}
    proxies = None
    p = os.environ.get("AI_VIDEO_PROXY") or os.environ.get("HTTPS_PROXY")
    if p:
        proxies = {"http": p, "https": p}

    full_prompt = f"{DEFAULT_STYLE_PROMPT}\n\n{prompt}"
    if ref_paths:
        files = [("image[]", (rp.name, rp.read_bytes(), "image/jpeg")) for rp in ref_paths if rp.exists()]
        resp = requests.post(
            "https://api.openai.com/v1/images/edits",
            headers=headers,
            data={"model": model, "prompt": full_prompt, "size": "1536x1024", "quality": "medium"},
            files=files,
            proxies=proxies,
            timeout=180,
        )
    else:
        resp = requests.post(
            "https://api.openai.com/v1/images/generations",
            headers=headers,
            json={"model": model, "prompt": full_prompt, "size": "1536x1024", "quality": "medium"},
            proxies=proxies,
            timeout=180,
        )
    resp.raise_for_status()
    b64 = resp.json()["data"][0]["b64_json"]
    img = Image.open(BytesIO(base64.b64decode(b64))).convert("RGB")
    img.save(out_path, quality=94)


def build_contact_sheet(ep_dir: Path, thumb_w: int = 320, cols: int = 4) -> Path | None:
    frames_dir = ep_dir / "frames"
    imgs = sorted([p for p in frames_dir.glob("*") if p.suffix.lower() in (".jpg", ".png") and not p.name.startswith("cover_")])
    if not imgs:
        return None
    thumb_h = int(thumb_w * 9 / 16)
    rows = math.ceil(len(imgs) / cols)
    sheet = Image.new("RGB", (cols * thumb_w, rows * (thumb_h + 24)), (24, 28, 34))
    draw = ImageDraw.Draw(sheet)
    for idx, p in enumerate(imgs):
        r, c = divmod(idx, cols)
        im = Image.open(p).convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        x, y = c * thumb_w, r * (thumb_h + 24)
        sheet.paste(im, (x, y))
        draw.text((x + 8, y + thumb_h + 4), p.stem, fill=(240, 232, 210))
    out = ep_dir / "out" / "frames_contact_sheet.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=90)
    print(f"Saved QA contact sheet: {out} ({len(imgs)} plates)")
    return out


def main():
    parser = argparse.ArgumentParser(description="Batch multi-reference storyboard image generator")
    parser.add_argument("episode_dir", help="Path to episode folder containing script_plan.json")
    parser.add_argument("--backend", choices=["gemini", "openai", "contact-sheet-only"], default="contact-sheet-only")
    parser.add_argument("--shots", default="", help="Comma-separated shot IDs to force-regenerate (e.g. s01,s08)")
    parser.add_argument("--overwrite", action="store_true", help="Regenerate even if output image already exists")
    args = parser.parse_args()

    ep_dir = Path(args.episode_dir).resolve()
    if args.backend == "contact-sheet-only":
        build_contact_sheet(ep_dir)
        return

    plan = json.loads((ep_dir / "script_plan.json").read_text(encoding="utf-8"))
    char_ref = REPO_ROOT / "assets_shared" / "character" / "protagonist_ref.jpg"
    target_ids = {s.strip() for s in args.shots.split(",") if s.strip()}

    for shot in plan["shots"]:
        sid = shot["id"]
        if target_ids and sid not in target_ids:
            continue
        if shot["visual_type"] in ("video_clip",) or shot.get("merged_into_prev"):
            continue
        img_rel = shot.get("image_file")
        prompt = shot.get("image_prompt")
        if not img_rel or not prompt:
            continue

        out_path = ep_dir / img_rel
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if out_path.exists() and not args.overwrite and sid not in target_ids:
            print(f"[SKIP] {sid} already exists: {out_path.name}")
            continue

        refs = []
        mp = shot.get("master_plate")
        if mp:
            for ext in (".jpg", ".png"):
                cand = ep_dir / "masters" / f"{mp}{ext}"
                if cand.exists():
                    refs.append(cand)
                    break
        if shot.get("use_character", True) and char_ref.exists():
            refs.append(char_ref)

        print(f"[GEN:{args.backend}] {sid} (refs={[r.name for r in refs]}) ...", flush=True)
        t0 = time.time()
        if args.backend == "gemini":
            generate_gemini(prompt, refs, out_path)
        else:
            generate_openai(prompt, refs, out_path)
        print(f"  OK -> {out_path.name} ({time.time() - t0:.1f}s)")

    build_contact_sheet(ep_dir)


if __name__ == "__main__":
    main()
