"""
Step 2 of Automated Pipeline: Multi-Reference Batch Image Generator & Contact Sheet Builder
Generates consistent 2D hand-drawn storyboard plates using Anchor-First two-phase workflow:
  - Phase 1 (`masters`): Empty master location plates (`masters/*.jpg`)
  - Phase 2 (`shots`):   Per-shot multi-reference image editing (`[master_plate + protagonist_ref + prompt]`)

Supports 4 pluggable backends:
  1. `--backend comfyui`           (Local RTX 5060 Ti ComfyUI :8188:
                                    Phase 1 / zero-ref -> Z-Image Turbo NVFP4 8-step;
                                    Phase 2 / multi-ref -> FLUX.2 Klein 4B FP8 4-step;
                                    shared qwen_3_4b_fp8_mixed text encoder, auto VRAM /free)
  2. `--backend gemini`            (Gemini Nano Banana / gemini-2.5-flash-image via GEMINI_API_KEY)
  3. `--backend openai`            (OpenAI gpt-image-1 image edit endpoint via OPENAI_API_KEY)
  4. `--backend contact-sheet-only`(Rebuild QA contact sheet from existing `frames/`)

Includes resume-on-skip, `--phase masters|shots|all`, `--shots` targeted regeneration,
deterministic `--seed` control, model-grouped execution (minimizes VRAM swaps), and QA contact sheet output.
"""
import argparse
import base64
import hashlib
import json
import math
import os
import subprocess
import sys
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
DEFAULT_COMFY_ROOT = Path(r"D:\work_doc\Pixelle\comfyUI")


def encode_b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


def save_pil_image(img: Image.Image, out_path: Path, target_size: tuple[int, int] | None = None):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = img.convert("RGB")
    if target_size and img.size != target_size:
        img = img.resize(target_size, Image.Resampling.LANCZOS)
    if out_path.suffix.lower() == ".png":
        img.save(out_path)
    else:
        img.save(out_path, quality=94)


def stable_seed(base_seed: int, item_id: str) -> int:
    digest = hashlib.sha256(f"{base_seed}:{item_id}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % (2**53 - 1)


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
                img = Image.open(BytesIO(base64.b64decode(inline["data"])))
                save_pil_image(img, out_path)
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
    img = Image.open(BytesIO(base64.b64decode(b64)))
    save_pil_image(img, out_path)


class ComfyUIClient:
    """Local ComfyUI HTTP client supporting Z-Image Turbo (T2I) and FLUX.2 Klein 4B (multi-ref edit)."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8188",
        t2i_model: str = "z_image_turbo_nvfp4.safetensors",
        t2i_vae: str = "ae.safetensors",
        t2i_steps: int = 8,
        edit_model: str = "flux-2-klein-4b-fp8.safetensors",
        edit_vae: str = "flux2-vae.safetensors",
        edit_steps: int = 4,
        clip_model: str = "qwen_3_4b_fp8_mixed.safetensors",
        auto_start: bool = False,
        comfy_root: Path | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.t2i_model = t2i_model
        self.t2i_vae = t2i_vae
        self.t2i_steps = t2i_steps
        self.edit_model = edit_model
        self.edit_vae = edit_vae
        self.edit_steps = edit_steps
        self.clip_model = clip_model
        self.comfy_root = comfy_root or Path(os.environ.get("COMFYUI_ROOT") or DEFAULT_COMFY_ROOT)
        self.sess = requests.Session()
        # Critical: bypass system HTTP_PROXY/HTTPS_PROXY (e.g., 127.0.0.1:7897) for localhost ComfyUI
        self.sess.trust_env = False
        self._uploaded_cache: dict[str, str] = {}
        self._spawned_proc: subprocess.Popen | None = None

        self._ensure_running(auto_start=auto_start)
        self._verify_models()

    def _is_alive(self) -> bool:
        try:
            r = self.sess.get(f"{self.base_url}/system_stats", timeout=3)
            return r.status_code == 200
        except Exception:
            return False

    def _ensure_running(self, auto_start: bool):
        if self._is_alive():
            print(f"[OK] Connected to local ComfyUI at {self.base_url}", flush=True)
            return

        if not auto_start:
            raise RuntimeError(
                f"ComfyUI is not reachable at {self.base_url}.\n"
                f"Start it first (or re-run with --auto-start-comfyui):\n"
                f"  cd {self.comfy_root}\n"
                f"  .\\venv\\Scripts\\python.exe main.py --listen 127.0.0.1 --port 8188"
            )

        py_exe = self.comfy_root / "venv" / "Scripts" / "python.exe"
        main_py = self.comfy_root / "main.py"
        if not py_exe.exists() or not main_py.exists():
            raise FileNotFoundError(f"Cannot auto-start ComfyUI: missing {py_exe} or {main_py}")

        print(f"[INFO] Auto-starting local ComfyUI from {self.comfy_root} ...", flush=True)
        env = os.environ.copy()
        env.setdefault("HF_HOME", r"D:\AI_Cache\.cache\huggingface")
        self._spawned_proc = subprocess.Popen(
            [str(py_exe), str(main_py), "--listen", "127.0.0.1", "--port", "8188"],
            cwd=str(self.comfy_root),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for _ in range(90):
            if self._is_alive():
                print(f"[OK] Local ComfyUI started at {self.base_url}", flush=True)
                return
            time.sleep(1)
        raise RuntimeError(f"Timed out waiting for ComfyUI at {self.base_url}")

    def _verify_models(self):
        checks = [
            ("UNETLoader", "unet_name", [self.t2i_model, self.edit_model]),
            ("CLIPLoader", "clip_name", [self.clip_model]),
            ("VAELoader", "vae_name", [self.t2i_vae, self.edit_vae]),
        ]
        missing = []
        for node, key, expected in checks:
            info = self.sess.get(f"{self.base_url}/object_info/{node}", timeout=15).json()
            choices = info[node]["input"]["required"][key][0]
            for name in expected:
                if name not in choices:
                    missing.append(f"{node}.{key}={name}")
        if missing:
            raise RuntimeError(f"ComfyUI is missing required model files: {', '.join(missing)}")

    def free_vram(self):
        try:
            self.sess.post(
                f"{self.base_url}/free",
                json={"unload_models": True, "free_memory": True},
                timeout=15,
            )
            print("[OK] ComfyUI VRAM freed (/free)", flush=True)
        except Exception as e:
            print(f"[WARN] Failed to call ComfyUI /free: {e}", flush=True)

    def upload_image(self, path: Path) -> str:
        resolved = str(path.resolve())
        stat = path.stat()
        cache_key = f"{resolved}:{stat.st_mtime_ns}:{stat.st_size}"
        if cache_key in self._uploaded_cache:
            return self._uploaded_cache[cache_key]

        mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
        # Prefix with short hash so different episodes with identical filenames (e.g., m1_river_valley.jpg) never collide
        short_hash = hashlib.md5(resolved.encode("utf-8")).hexdigest()[:8]
        remote_name = f"bj_{short_hash}_{path.name}"
        with open(path, "rb") as f:
            r = self.sess.post(
                f"{self.base_url}/upload/image",
                files={"image": (remote_name, f, mime)},
                data={"overwrite": "true"},
                timeout=30,
            )
        r.raise_for_status()
        uploaded = r.json()["name"]
        self._uploaded_cache[cache_key] = uploaded
        return uploaded

    def build_zimage_t2i_graph(self, prompt: str, width: int, height: int, seed: int, prefix: str) -> dict:
        full_prompt = f"{DEFAULT_STYLE_PROMPT}\n\n{prompt}"
        return {
            "1": {"class_type": "UNETLoader", "inputs": {"unet_name": self.t2i_model, "weight_dtype": "default"}},
            "2": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": 3.0}},
            "3": {"class_type": "CLIPLoader", "inputs": {"clip_name": self.clip_model, "type": "lumina2", "device": "default"}},
            "4": {"class_type": "VAELoader", "inputs": {"vae_name": self.t2i_vae}},
            "5": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["3", 0], "text": full_prompt}},
            "6": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["5", 0]}},
            "7": {"class_type": "EmptySD3LatentImage", "inputs": {"width": width, "height": height, "batch_size": 1}},
            "8": {
                "class_type": "KSampler",
                "inputs": {
                    "model": ["2", 0],
                    "positive": ["5", 0],
                    "negative": ["6", 0],
                    "latent_image": ["7", 0],
                    "seed": seed,
                    "steps": self.t2i_steps,
                    "cfg": 1.0,
                    "sampler_name": "res_multistep",
                    "scheduler": "simple",
                    "denoise": 1.0,
                },
            },
            "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["4", 0]}},
            "10": {"class_type": "SaveImage", "inputs": {"images": ["9", 0], "filename_prefix": prefix}},
        }

    def build_flux2_multiref_graph(
        self,
        prompt: str,
        ref_names: list[str],
        width: int,
        height: int,
        seed: int,
        prefix: str,
    ) -> dict:
        full_prompt = f"{DEFAULT_STYLE_PROMPT}\n\n{prompt}"
        graph: dict[str, dict] = {
            "1": {"class_type": "UNETLoader", "inputs": {"unet_name": self.edit_model, "weight_dtype": "default"}},
            "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": self.clip_model, "type": "flux2", "device": "default"}},
            "3": {"class_type": "VAELoader", "inputs": {"vae_name": self.edit_vae}},
            "10": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": full_prompt}},
            "11": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["10", 0]}},
        }

        pos_ref = ["10", 0]
        neg_ref = ["11", 0]
        next_id = 20
        for rname in ref_names:
            load_id = str(next_id)
            scale_id = str(next_id + 1)
            enc_id = str(next_id + 2)
            pos_id = str(next_id + 3)
            neg_id = str(next_id + 4)
            next_id += 5

            graph[load_id] = {"class_type": "LoadImage", "inputs": {"image": rname}}
            graph[scale_id] = {
                "class_type": "ImageScaleToTotalPixels",
                "inputs": {
                    "image": [load_id, 0],
                    "upscale_method": "nearest-exact",
                    "megapixels": 1.0,
                    "resolution_steps": 1,
                },
            }
            graph[enc_id] = {"class_type": "VAEEncode", "inputs": {"pixels": [scale_id, 0], "vae": ["3", 0]}}
            graph[pos_id] = {"class_type": "ReferenceLatent", "inputs": {"conditioning": pos_ref, "latent": [enc_id, 0]}}
            graph[neg_id] = {"class_type": "ReferenceLatent", "inputs": {"conditioning": neg_ref, "latent": [enc_id, 0]}}
            pos_ref = [pos_id, 0]
            neg_ref = [neg_id, 0]

        graph["100"] = {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": width, "height": height, "batch_size": 1}}
        graph["101"] = {"class_type": "Flux2Scheduler", "inputs": {"steps": self.edit_steps, "width": width, "height": height}}
        graph["102"] = {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}}
        graph["103"] = {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}}
        graph["104"] = {
            "class_type": "CFGGuider",
            "inputs": {"model": ["1", 0], "positive": pos_ref, "negative": neg_ref, "cfg": 1.0},
        }
        graph["105"] = {
            "class_type": "SamplerCustomAdvanced",
            "inputs": {
                "noise": ["103", 0],
                "guider": ["104", 0],
                "sampler": ["102", 0],
                "sigmas": ["101", 0],
                "latent_image": ["100", 0],
            },
        }
        graph["106"] = {"class_type": "VAEDecode", "inputs": {"samples": ["105", 0], "vae": ["3", 0]}}
        graph["107"] = {"class_type": "SaveImage", "inputs": {"images": ["106", 0], "filename_prefix": prefix}}
        return graph

    def execute_and_save(self, graph: dict, out_path: Path, target_size: tuple[int, int]):
        r = self.sess.post(f"{self.base_url}/prompt", json={"prompt": graph}, timeout=30)
        if r.status_code != 200:
            raise RuntimeError(f"ComfyUI /prompt failed ({r.status_code}): {r.text}")
        pid = r.json()["prompt_id"]

        while True:
            hist = self.sess.get(f"{self.base_url}/history/{pid}", timeout=15).json()
            if pid in hist:
                rec = hist[pid]
                status = rec.get("status", {})
                if status.get("status_str") == "error":
                    raise RuntimeError(f"ComfyUI execution error for {out_path.name}: {json.dumps(status)[:600]}")
                for out in rec.get("outputs", {}).values():
                    images = out.get("images") or []
                    if images:
                        info = images[0]
                        img_resp = self.sess.get(
                            f"{self.base_url}/view",
                            params={
                                "filename": info["filename"],
                                "subfolder": info.get("subfolder", ""),
                                "type": info.get("type", "output"),
                            },
                            timeout=30,
                        )
                        img_resp.raise_for_status()
                        img = Image.open(BytesIO(img_resp.content))
                        save_pil_image(img, out_path, target_size=target_size)
                        return
                raise RuntimeError(f"ComfyUI finished prompt {pid} without returning any image.")
            time.sleep(0.4)

    def generate(
        self,
        prompt: str,
        ref_paths: list[Path],
        out_path: Path,
        width: int,
        height: int,
        seed: int,
        prefix: str,
    ):
        valid_refs = [rp for rp in ref_paths if rp.exists()]
        if valid_refs:
            ref_names = [self.upload_image(rp) for rp in valid_refs]
            graph = self.build_flux2_multiref_graph(
                prompt=prompt,
                ref_names=ref_names,
                width=width,
                height=height,
                seed=seed,
                prefix=prefix,
            )
        else:
            graph = self.build_zimage_t2i_graph(
                prompt=prompt,
                width=width,
                height=height,
                seed=seed,
                prefix=prefix,
            )
        self.execute_and_save(graph, out_path, target_size=(width, height))


def build_contact_sheet(ep_dir: Path, thumb_w: int = 320, cols: int = 4) -> Path | None:
    frames_dir = ep_dir / "frames"
    imgs = sorted(
        [p for p in frames_dir.glob("*") if p.suffix.lower() in (".jpg", ".png") and not p.name.startswith("cover_")]
    )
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


def resolve_master_path(ep_dir: Path, master_id: str) -> Path | None:
    if not master_id:
        return None
    p = Path(master_id)
    if p.suffix.lower() in (".jpg", ".jpeg", ".png"):
        cand = p if p.is_absolute() else (ep_dir / p if (ep_dir / p).exists() else ep_dir / "masters" / p.name)
        return cand if cand.exists() else None
    for ext in (".jpg", ".png", ".jpeg"):
        cand = ep_dir / "masters" / f"{master_id}{ext}"
        if cand.exists():
            return cand
    return None


def collect_jobs(
    ep_dir: Path,
    plan: dict,
    phase: str,
    target_ids: set[str],
    overwrite: bool,
    prefer_single_char: bool = False,
) -> tuple[list[dict], list[dict]]:
    """Collect pending Phase 1 (masters) and Phase 2 (shots) generation jobs."""
    char_dir = REPO_ROOT / "assets_shared" / "character"
    single_ref = char_dir / "protagonist_single.jpg"
    sheet_ref = char_dir / "protagonist_ref.jpg"
    char_ref = single_ref if (prefer_single_char and single_ref.exists()) else sheet_ref
    master_jobs: list[dict] = []
    shot_jobs: list[dict] = []

    if phase in ("masters", "all"):
        for m in plan.get("masters", []):
            mid = m["id"]
            if target_ids and mid not in target_ids:
                continue
            prompt = m.get("image_prompt")
            img_rel = m.get("image_file") or f"masters/{mid}.jpg"
            if not prompt:
                continue
            out_path = ep_dir / img_rel
            if out_path.exists() and not overwrite and mid not in target_ids:
                print(f"[SKIP:master] {mid} already exists: {out_path.name}")
                continue
            refs: list[Path] = []
            for extra in m.get("reference_images", []):
                rp = Path(extra) if Path(extra).is_absolute() else ep_dir / extra
                if rp.exists():
                    refs.append(rp)
            master_jobs.append({"id": mid, "kind": "master", "prompt": prompt, "refs": refs, "out_path": out_path})

    if phase in ("shots", "all"):
        for shot in plan.get("shots", []):
            sid = shot["id"]
            if target_ids and sid not in target_ids:
                continue
            if shot.get("visual_type") in ("video_clip",) or shot.get("merged_into_prev"):
                continue
            img_rel = shot.get("image_file")
            prompt = shot.get("image_prompt")
            if not img_rel or not prompt:
                continue
            out_path = ep_dir / img_rel
            if out_path.exists() and not overwrite and sid not in target_ids:
                print(f"[SKIP:shot] {sid} already exists: {out_path.name}")
                continue
            shot_jobs.append(
                {
                    "id": sid,
                    "kind": "shot",
                    "prompt": prompt,
                    "master_plate": shot.get("master_plate"),
                    "use_character": shot.get("use_character", True),
                    "extra_refs": shot.get("reference_images", []),
                    "char_ref": char_ref,
                    "out_path": out_path,
                }
            )

    return master_jobs, shot_jobs


def resolve_shot_refs(ep_dir: Path, job: dict) -> list[Path]:
    refs: list[Path] = []
    mp = job.get("master_plate")
    if mp:
        mp_path = resolve_master_path(ep_dir, mp)
        if mp_path:
            refs.append(mp_path)
        else:
            print(f"  [WARN] master_plate '{mp}' not found on disk for {job['id']}; falling back without it.")
    if job.get("use_character", True) and job["char_ref"].exists():
        refs.append(job["char_ref"])
    for extra in job.get("extra_refs", []):
        rp = Path(extra) if Path(extra).is_absolute() else ep_dir / extra
        if rp.exists() and rp not in refs:
            refs.append(rp)
    return refs


def main():
    parser = argparse.ArgumentParser(description="Batch multi-reference storyboard image generator")
    parser.add_argument("episode_dir", help="Path to episode folder containing script_plan.json")
    parser.add_argument(
        "--backend",
        choices=["comfyui", "gemini", "openai", "contact-sheet-only"],
        default="contact-sheet-only",
    )
    parser.add_argument("--phase", choices=["masters", "shots", "all"], default="all", help="Generate masters, shots, or both")
    parser.add_argument("--shots", default="", help="Comma-separated master/shot IDs to force-regenerate (e.g. m1_valley,s01,s08)")
    parser.add_argument("--overwrite", action="store_true", help="Regenerate even if output image already exists")
    parser.add_argument("--seed", type=int, default=202601, help="Base deterministic seed for ComfyUI backend")
    parser.add_argument("--width", type=int, default=0, help="Override image width (default: script_plan.json width)")
    parser.add_argument("--height", type=int, default=0, help="Override image height (default: script_plan.json height)")
    parser.add_argument("--comfyui-url", default="http://127.0.0.1:8188", help="Local ComfyUI server URL")
    parser.add_argument("--comfyui-root", default=None, help="ComfyUI checkout directory (for --auto-start-comfyui)")
    parser.add_argument("--auto-start-comfyui", action="store_true", help="Auto-launch local ComfyUI if not running")
    parser.add_argument("--comfy-t2i-model", default="z_image_turbo_nvfp4.safetensors", help="ComfyUI T2I model (zero-ref)")
    parser.add_argument("--comfy-edit-model", default="flux-2-klein-4b-fp8.safetensors", help="ComfyUI multi-ref edit model")
    parser.add_argument("--comfy-clip", default="qwen_3_4b_fp8_mixed.safetensors", help="Shared Qwen3-4B CLIP text encoder")
    parser.add_argument("--no-free-vram", action="store_true", help="Keep models loaded in ComfyUI VRAM after batch finishes")
    args = parser.parse_args()

    ep_dir = Path(args.episode_dir).resolve()
    if args.backend == "contact-sheet-only":
        build_contact_sheet(ep_dir)
        return

    plan = json.loads((ep_dir / "script_plan.json").read_text(encoding="utf-8-sig"))
    width = args.width or int(plan.get("width", 1280))
    height = args.height or int(plan.get("height", 720))
    target_ids = {s.strip() for s in args.shots.split(",") if s.strip()}

    master_jobs, shot_jobs = collect_jobs(
        ep_dir,
        plan,
        args.phase,
        target_ids,
        args.overwrite,
        prefer_single_char=(args.backend == "comfyui"),
    )
    if not master_jobs and not shot_jobs:
        print("[INFO] No pending images to generate.")
        build_contact_sheet(ep_dir)
        return

    comfy: ComfyUIClient | None = None
    if args.backend == "comfyui":
        comfy = ComfyUIClient(
            base_url=args.comfyui_url,
            t2i_model=args.comfy_t2i_model,
            edit_model=args.comfy_edit_model,
            clip_model=args.comfy_clip,
            auto_start=args.auto_start_comfyui,
            comfy_root=Path(args.comfyui_root) if args.comfyui_root else None,
        )

    t_all = time.time()
    generated = 0
    try:
        # Phase 1: Generate empty master plates first so Phase 2 shots can immediately reference them
        if master_jobs:
            print(f"\n=== Phase 1: Generating {len(master_jobs)} Master Location Plates ===", flush=True)
            for idx, job in enumerate(master_jobs, start=1):
                refs = job["refs"]
                mode_tag = "edit" if refs else "t2i"
                print(
                    f"[GEN:{args.backend}:{mode_tag} {idx}/{len(master_jobs)}] {job['id']} (refs={[r.name for r in refs]}) ...",
                    flush=True,
                )
                t0 = time.time()
                if args.backend == "comfyui":
                    assert comfy is not None
                    comfy.generate(
                        prompt=job["prompt"],
                        ref_paths=refs,
                        out_path=job["out_path"],
                        width=width,
                        height=height,
                        seed=stable_seed(args.seed, job["id"]),
                        prefix=f"{plan.get('episode_id', 'ep')}_{job['id']}",
                    )
                elif args.backend == "gemini":
                    generate_gemini(job["prompt"], refs, job["out_path"])
                else:
                    generate_openai(job["prompt"], refs, job["out_path"])
                generated += 1
                print(f"  OK -> {job['out_path'].name} ({time.time() - t0:.1f}s)", flush=True)

            # Unload Phase 1 T2I model cleanly before loading Phase 2 multi-ref model on 8GB VRAM
            if comfy is not None and shot_jobs:
                comfy.free_vram()

        # Phase 2: Resolve refs for shots; for ComfyUI, group zero-ref (Z-Image) before multi-ref (FLUX.2 Klein)
        # to eliminate repeated model swapping across 180+ shot episodes!
        if shot_jobs:
            resolved_shots = []
            for job in shot_jobs:
                job["refs"] = resolve_shot_refs(ep_dir, job)
                resolved_shots.append(job)

            if args.backend == "comfyui":
                t2i_shots = [j for j in resolved_shots if not j["refs"]]
                ref_shots = [j for j in resolved_shots if j["refs"]]
                batches = [("Z-Image Turbo T2I", t2i_shots), ("FLUX.2 Klein 4B Multi-Ref", ref_shots)]
            else:
                batches = [(f"{args.backend} shots", resolved_shots)]

            total_shots = len(resolved_shots)
            done_shots = 0
            for batch_idx, (batch_name, batch_jobs) in enumerate(batches):
                if not batch_jobs:
                    continue
                print(f"\n=== Phase 2 ({batch_name}): Generating {len(batch_jobs)} Storyboard Shots ===", flush=True)
                for job in batch_jobs:
                    done_shots += 1
                    refs = job["refs"]
                    print(
                        f"[GEN:{args.backend} {done_shots}/{total_shots}] {job['id']} (refs={[r.name for r in refs]}) ...",
                        flush=True,
                    )
                    t0 = time.time()
                    if args.backend == "comfyui":
                        assert comfy is not None
                        comfy.generate(
                            prompt=job["prompt"],
                            ref_paths=refs,
                            out_path=job["out_path"],
                            width=width,
                            height=height,
                            seed=stable_seed(args.seed, job["id"]),
                            prefix=f"{plan.get('episode_id', 'ep')}_{job['id']}",
                        )
                    elif args.backend == "gemini":
                        generate_gemini(job["prompt"], refs, job["out_path"])
                    else:
                        generate_openai(job["prompt"], refs, job["out_path"])
                    generated += 1
                    print(f"  OK -> {job['out_path'].name} ({time.time() - t0:.1f}s)", flush=True)

                # Free VRAM between T2I batch and Multi-Ref batch
                if comfy is not None and batch_idx == 0 and len(batches) > 1 and batches[1][1]:
                    comfy.free_vram()
    finally:
        if comfy is not None and not args.no_free_vram:
            comfy.free_vram()

    print(f"\nDONE! Generated {generated} image(s) in {time.time() - t_all:.1f}s.", flush=True)
    build_contact_sheet(ep_dir)


if __name__ == "__main__":
    main()
