"""
Compositing helper for consistent 2D character placement onto master plates
and cinematic shot-size framing (medium close-up vs wide establishing shot).
Uses flood-fill background matting on the pure-white character reference sheet
so the cream head and hat keep 100% solid opacity while outer white turns clean alpha.
"""
from collections import deque
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def extract_pose(sheet: Image.Image, x0_frac: float, x1_frac: float) -> Image.Image:
    w, h = sheet.size
    crop = sheet.crop((int(w * x0_frac), 0, int(w * x1_frac), h)).convert("RGBA")
    arr = np.array(crop)
    H, W = arr.shape[:2]

    # Detect exterior white background via BFS flood-fill from borders so interior cream face is untouched!
    rgb = arr[:, :, :3].astype(np.int16)
    is_near_white = (rgb[:, :, 0] > 238) & (rgb[:, :, 1] > 238) & (rgb[:, :, 2] > 236)
    visited = np.zeros((H, W), dtype=bool)
    q = deque()
    for x in range(W):
        for y in (0, H - 1):
            if is_near_white[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))
    for y in range(H):
        for x in (0, W - 1):
            if is_near_white[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < H and 0 <= nx < W and not visited[ny, nx] and is_near_white[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    # Also remove enclosed pure-white gaps inside arm/basket loops (below the head, pure white R>240,G>240,B>240 & low saturation)
    sat = rgb.max(axis=2) - rgb.min(axis=2)
    head_cutoff = int(H * 0.42)
    inner_pure_white = (rgb[:, :, 0] > 238) & (rgb[:, :, 1] > 238) & (rgb[:, :, 2] > 238) & (sat < 14)
    inner_pure_white[:head_cutoff, :] = False
    visited |= inner_pure_white

    alpha = np.where(visited, 0, 255).astype(np.uint8)
    # Soft feather 1px fringe on white halo pixels adjacent to background
    bg_dilated = np.zeros_like(visited)
    bg_dilated[1:, :] |= visited[:-1, :]
    bg_dilated[:-1, :] |= visited[1:, :]
    bg_dilated[:, 1:] |= visited[:, :-1]
    bg_dilated[:, :-1] |= visited[:, 1:]
    lum = rgb.mean(axis=2)
    fringe = bg_dilated & (~visited) & (lum > 170) & (sat < 22)
    alpha[fringe] = np.clip((255 - lum[fringe]) * 2.6, 0, 255).astype(np.uint8)

    arr[:, :, 3] = alpha
    out = Image.fromarray(arr)
    bbox = out.getbbox()
    return out.crop(bbox) if bbox else out


def composite_char(bg: Image.Image, char_rgba: Image.Image, scale_h_frac: float, cx_frac: float, foot_y_frac: float) -> Image.Image:
    bg = bg.convert("RGBA")
    bw, bh = bg.size
    target_h = int(bh * scale_h_frac)
    cw, ch = char_rgba.size
    target_w = int(cw * (target_h / ch))
    ch_res = char_rgba.resize((target_w, target_h), Image.Resampling.LANCZOS)

    x = int(bw * cx_frac - target_w / 2)
    y = int(bh * foot_y_frac - target_h)

    # Soft grounded contact shadow beneath feet
    shadow = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(shadow)
    sw = int(target_w * 0.56)
    sh = max(8, int(target_h * 0.045))
    sx = int(bw * cx_frac)
    sy = int(bh * foot_y_frac - sh * 0.25)
    draw.ellipse((sx - sw // 2, sy - sh // 2, sx + sw // 2, sy + sh // 2), fill=(24, 22, 18, 88))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=4))

    bg = Image.alpha_composite(bg, shadow)
    bg.alpha_composite(ch_res, (x, y))
    return bg.convert("RGB")


def main():
    repo_root = Path(__file__).resolve().parent.parent
    ep = repo_root / "episodes" / "ep01_dujiangyan_pilot"
    sheet = Image.open(repo_root / "assets_shared" / "character" / "protagonist_ref.jpg")
    m2 = Image.open(ep / "masters/m2_worksite_bank.jpg")
    s12_full = Image.open(ep / "frames/s12_land_full.jpg")
    s01 = Image.open(ep / "frames/s01_hero_flood.jpg")

    # Pose 2 (center): pointing forward with wooden staff
    pose_point = extract_pose(sheet, 0.34, 0.65)
    # Pose 3 (right): carrying woven bamboo basket of stones
    pose_basket = extract_pose(sheet, 0.65, 0.98)

    # Shot 03: Wide worksite riverbank, protagonist standing cleanly on open sand flat beside the bamboo cages
    s03 = composite_char(m2, pose_point, scale_h_frac=0.36, cx_frac=0.425, foot_y_frac=0.635)
    s03.save(ep / "frames/s03_libing_plan.jpg", quality=94)
    print("Saved s03_libing_plan.jpg")

    # Shot 04: Medium close-up cropped onto the woven bamboo cages & cobbles with basket-carrying protagonist on open sand beside cages
    w, h = m2.size
    crop_box = (int(w * 0.02), int(h * 0.22), int(w * 0.82), int(h * 0.98))
    m2_close = m2.crop(crop_box).resize((w, h), Image.Resampling.LANCZOS)
    s04 = composite_char(m2_close, pose_basket, scale_h_frac=0.45, cx_frac=0.525, foot_y_frac=0.63)
    s04.save(ep / "frames/s04_bamboo_cages.jpg", quality=94)
    print("Saved s04_bamboo_cages.jpg")

    # Shot 12: Medium shot focusing purely on the completed Yuzui levee & lush irrigated village fields (keep protagonist fully off-frame so Shot 13 reveals him!)
    fw, fh = s12_full.size
    s12_mid = s12_full.crop((int(fw * 0.28), int(fh * 0.22), fw, int(fh * 0.94))).resize((fw, fh), Image.Resampling.LANCZOS)
    s12_mid.save(ep / "frames/s12_fertile_plain.jpg", quality=94)
    print("Saved s12_fertile_plain.jpg")

    # Shot 13: Full wide establishing finale pulling back to reveal protagonist smiling over the entire valley
    s12_full.save(ep / "frames/s13_modern_end.jpg", quality=94)
    print("Saved s13_modern_end.jpg")

    # Cover base: dramatic tighter crop on Shot 01 putting protagonist larger on left + raging Min River right
    cw, ch = s01.size
    cover_crop = s01.crop((int(cw * 0.02), int(ch * 0.12), int(cw * 0.88), int(ch * 0.98))).resize((1280, 720), Image.Resampling.LANCZOS)
    cover_crop.save(ep / "frames/cover_base.jpg", quality=95)
    print("Saved cover_base.jpg")


if __name__ == "__main__":
    main()
