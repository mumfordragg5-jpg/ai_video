"""
Resumable, zero-C-drive-cache downloader for Bronze & Jade local ComfyUI models:
  - Shared text encoder : qwen_3_4b_fp8_mixed.safetensors (5.25 GB)
  - Z-Image Turbo NVFP4 : z_image_turbo_nvfp4.safetensors (4.20 GB) + ae.safetensors (0.31 GB)
  - FLUX.2 Klein 4B FP8 : flux-2-klein-4b-fp8.safetensors (3.79 GB) + flux2-vae.safetensors (0.31 GB)
Total: ~13.86 GB directly into D:\work_doc\Pixelle\comfyUI\models\
"""
import os
import sys
import time
from pathlib import Path
import requests

COMFY_MODELS = Path(r"D:\work_doc\Pixelle\comfyUI\models")
PROXY = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY") or "http://127.0.0.1:7897"
PROXIES = {"http": PROXY, "https": PROXY} if PROXY else None

TARGETS = [
    (
        "vae/ae.safetensors",
        "https://huggingface.co/Comfy-Org/z_image_turbo/resolve/main/split_files/vae/ae.safetensors",
    ),
    (
        "vae/flux2-vae.safetensors",
        "https://huggingface.co/Comfy-Org/flux2-klein/resolve/main/split_files/vae/flux2-vae.safetensors",
    ),
    (
        "diffusion_models/flux-2-klein-4b-fp8.safetensors",
        "https://huggingface.co/black-forest-labs/FLUX.2-klein-4b-fp8/resolve/main/flux-2-klein-4b-fp8.safetensors",
    ),
    (
        "diffusion_models/z_image_turbo_nvfp4.safetensors",
        "https://huggingface.co/Comfy-Org/z_image_turbo/resolve/main/split_files/diffusion_models/z_image_turbo_nvfp4.safetensors",
    ),
    (
        "text_encoders/qwen_3_4b_fp8_mixed.safetensors",
        "https://huggingface.co/Comfy-Org/z_image_turbo/resolve/main/split_files/text_encoders/qwen_3_4b_fp8_mixed.safetensors",
    ),
]


def get_remote_size(session: requests.Session, url: str) -> int:
    for attempt in range(1, 7):
        try:
            r = session.head(url, proxies=PROXIES, allow_redirects=True, timeout=(20, 30))
            r.raise_for_status()
            cl = int(r.headers.get("content-length", 0))
            if cl > 0:
                return cl
        except Exception as e:
            print(f"  [HEAD retry {attempt}] {e}", flush=True)
            time.sleep(min(10, attempt * 2))
    raise RuntimeError(f"Failed to resolve remote size for {url}")


def download_resumable(session: requests.Session, rel_path: str, url: str):
    dst = COMFY_MODELS / rel_path
    dst.parent.mkdir(parents=True, exist_ok=True)
    part = dst.with_suffix(dst.suffix + ".part")

    total = get_remote_size(session, url)
    if dst.exists() and dst.stat().st_size == total:
        print(f"[SKIP] {rel_path} already complete ({total / (1024**3):.2f} GB)", flush=True)
        return

    print(f"\n[DOWN] {rel_path} ({total / (1024**3):.2f} GB)", flush=True)
    t_start = time.time()
    max_retries = 20

    for attempt in range(1, max_retries + 1):
        have = part.stat().st_size if part.exists() else 0
        if have > total:
            part.unlink()
            have = 0
        if have == total:
            part.replace(dst)
            print(f"[OK] {rel_path} complete!", flush=True)
            return

        headers = {"Range": f"bytes={have}-"} if have > 0 else {}
        try:
            with session.get(
                url,
                headers=headers,
                proxies=PROXIES,
                stream=True,
                allow_redirects=True,
                timeout=(20, 45),
            ) as r:
                if have > 0 and r.status_code == 200:
                    # Server ignored Range; restart cleanly
                    have = 0
                    mode = "wb"
                elif r.status_code in (200, 206):
                    mode = "ab" if have > 0 else "wb"
                else:
                    r.raise_for_status()

                last_log = time.time()
                got_session = 0
                t_seg = time.time()
                with open(part, mode) as f:
                    for chunk in r.iter_content(chunk_size=1024 * 1024):
                        if not chunk:
                            continue
                        f.write(chunk)
                        have += len(chunk)
                        got_session += len(chunk)
                        now = time.time()
                        if now - last_log >= 5.0 or have >= total:
                            pct = have * 100.0 / total
                            spd = got_session / max(0.1, now - t_seg) / (1024 * 1024)
                            print(
                                f"  {rel_path}: {have / (1024**3):.2f}/{total / (1024**3):.2f} GB ({pct:5.1f}%) @ {spd:5.1f} MB/s",
                                flush=True,
                            )
                            last_log = now

            if part.stat().st_size == total:
                part.replace(dst)
                elapsed = time.time() - t_start
                avg_spd = total / max(0.1, elapsed) / (1024 * 1024)
                print(
                    f"[OK] {rel_path} saved ({total / (1024**3):.2f} GB in {elapsed:.1f}s, avg {avg_spd:.1f} MB/s)",
                    flush=True,
                )
                return
            else:
                print(
                    f"  [WARN] Stream ended early at {part.stat().st_size}/{total}, retrying ({attempt}/{max_retries})...",
                    flush=True,
                )
        except Exception as e:
            print(f"  [ERR retry {attempt}/{max_retries}] {e}", flush=True)
            time.sleep(min(15, attempt * 2))

    raise RuntimeError(f"Failed to complete download for {rel_path} after {max_retries} attempts.")


def main():
    print(f"Target dir: {COMFY_MODELS}", flush=True)
    print(f"Proxy     : {PROXY}", flush=True)
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0 ComfyUI-Model-Downloader/1.0"})
    t0 = time.time()
    for rel_path, url in TARGETS:
        download_resumable(session, rel_path, url)
    print(f"\nALL 5 MODEL FILES COMPLETE in {(time.time() - t0)/60:.1f} min!", flush=True)


if __name__ == "__main__":
    main()
