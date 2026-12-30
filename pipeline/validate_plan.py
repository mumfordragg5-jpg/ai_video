"""
Automated Script & Storyboard Plan Validator for Bronze & Jade (`ai_video`).
Validates `script_plan.json` BEFORE spending GPU/API time generating 150-200 images or TTS:
  1. JSON schema, required top-level fields, YouTube title <= 100 chars
  2. First-frame zero-black rule (shot 0 must be `title_scene` with `title_overlay`)
  3. Shot count, word count, estimated duration, and pacing check (long-form 8-19m vs `--pilot`)
  4. Per-shot narration word budget (flags empty or overly long > 24-26 word shots)
  5. Anchor-First `master_plate` closure (every referenced master exists on disk or in `masters[]`)
  6. ComfyUI prompt checks (missing `image_prompt`, forbidden AI-text requests, missing single-char hint)
  7. Chinese proper-noun `tts_text` phonetic coverage check
  8. Anti-AI-slop cliché detector
"""
import argparse
import json
import re
import sys
from pathlib import Path


# High-risk Chinese proper nouns that English TTS frequently mispronounces without `tts_text`
CHINESE_PHONETIC_WATCHLIST = {
    "Qin": "Chin",
    "Qing": "Ching",
    "Zhou": "Joh",
    "Sui": "Sway",
    "Xia": "Shyah",
    "Yuan": "Yoo-ahn",
    "Xiongnu": "Shyong-noo",
    "Sichuan": "Sichwan",
    "Dujiangyan": "Doo-jyang-yen",
    "Yuzui": "Yoo-zway",
    "Feishayan": "Fay-shah-yen",
    "Baopingkou": "Bow-ping-koh",
    "Zhaozhou": "Jow-joh",
    "Chang'an": "Chahng-ahn",
    "Luoyang": "Lwo-yahng",
    "Xianyang": "Shyan-yahng",
    "Kaifeng": "Kye-fung",
    "Hangzhou": "Hahng-joh",
    "Dunhuang": "Doon-hwahng",
    "Qilian": "Chee-lyan",
    "Yulei": "Yoo-lay",
    "Li Bing": "Lee Bing",
    "Qin Shi Huang": "Chin Shur Hwahng",
    "Ying Zheng": "Ying Jung",
    "Zhao Gao": "Jow Gow",
    "Xiang Yu": "Shyahng Yoo",
    "Cao Cao": "Tsow Tsow",
    "Zhuge Liang": "Joo-guh Lyahng",
    "Shen Kuo": "Shun Kwo",
    "Zheng He": "Jung Huh",
    "Qianlong": "Chyan-long",
    "Kangxi": "Kahng-shee",
    "Wu Zetian": "Woo Dzuh-tyan",
    "Siheyuan": "Suh-huh-yoo-ahn",
    "Dougong": "Doh-gong",
    "Shan Hai Jing": "Shahn Hye Jing",
}

AI_SLOP_PATTERNS = [
    r"\bdelve\b",
    r"\bdelving\b",
    r"\btapestry\b",
    r"\bannals of history\b",
    r"\btestament to\b",
    r"\bshrouded in mystery\b",
    r"\bembark on a journey\b",
    r"\bdouble-edged sword\b",
    r"\bunsung hero\b",
    r"\bit is worth noting\b",
    r"\bfast forward to today\b",
    r"\bin conclusion\b",
    r"\bfurthermore\b",
    r"\bmoreover\b",
]

# Unhedged absolutist historical/engineering claims that invite comment-section fact-checkers
OVERCLAIM_PATTERNS = [
    r"\bnever stopped\b",
    r"\bnot a single minute\b",
    r"\b0\s*min\b",
    r"\bzero downtime\b",
    r"\bworld'?s oldest\b",
    r"\bonly one (?:in history|left|that survived)\b",
    r"\bevery (?:ancient|other) .*?\bdied\b",
    r"\bcompletely intact\b",
    r"\ball \d+ core works\b",
    r"\b100%\b",
]

PROMPT_TEXT_RISK_PATTERNS = [
    r"\bwith (?:the )?(?:text|words|label|title|caption)\s+['\"]",
    r"\bwritten on\b",
    r"\blettering\b",
    r"\btypography\b",
    r"\bcalligraphy text\b",
]

VALID_VISUAL_TYPES = {
    "title_scene",
    "scene",
    "diagram",
    "diagram_continuation",
    "scene_stats",
    "notepad_card",
    "video_clip",
    "end_scene",
}


def count_words(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*", text or ""))


def resolve_plan_path(target: str) -> tuple[Path, Path]:
    p = Path(target).resolve()
    if p.is_dir():
        return p, p / "script_plan.json"
    return p.parent, p


def master_exists(ep_dir: Path, master_id: str, declared_masters: set[str]) -> bool:
    if master_id in declared_masters:
        return True
    p = Path(master_id)
    if p.suffix.lower() in (".jpg", ".jpeg", ".png"):
        return (ep_dir / p).exists() or (ep_dir / "masters" / p.name).exists()
    for ext in (".jpg", ".png", ".jpeg"):
        if (ep_dir / "masters" / f"{master_id}{ext}").exists():
            return True
    return False


def validate(
    ep_dir: Path,
    plan_path: Path,
    pilot: bool = False,
    min_sec: float = 480.0,
    max_sec: float = 1140.0,
    words_per_sec: float = 2.45,
) -> tuple[list[str], list[str], dict]:
    errors: list[str] = []
    warnings: list[str] = []

    if not plan_path.exists():
        return [f"Missing file: {plan_path}"], warnings, {}

    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        return [f"Invalid JSON in {plan_path}: {exc}"], warnings, {}

    # 1. Top-level fields
    for field in ("episode_id", "channel", "title", "fps", "width", "height", "shots"):
        if field not in plan:
            errors.append(f"Missing top-level field: '{field}'")

    title = str(plan.get("title", ""))
    if len(title) > 100:
        errors.append(f"YouTube title exceeds 100 chars ({len(title)} chars): {title}")
    elif len(title) < 15:
        warnings.append(f"Title looks very short ({len(title)} chars): {title}")

    if "cover" not in plan or not isinstance(plan["cover"], dict):
        warnings.append("Missing top-level 'cover' object for 16:9 and 3:4 cover rendering.")

    # Native resolution & TTS pacing standards for new long-form episodes
    if not pilot:
        if int(plan.get("width", 0)) < 1920 or int(plan.get("height", 0)) < 1080:
            warnings.append(
                f"Canvas is {plan.get('width')}x{plan.get('height')}; recommend native 1920x1080 so Playwright overlays render without upscaling."
            )
        cosy_spd = plan.get("cosyvoice_speed")
        if cosy_spd is not None and float(cosy_spd) <= 1.0:
            warnings.append(f"cosyvoice_speed={cosy_spd} tends to pace slowly (~123 WPM); recommend 1.08-1.12.")

    # 2. Masters check
    masters_list = plan.get("masters", [])
    declared_masters: set[str] = set()
    if masters_list:
        if not isinstance(masters_list, list):
            errors.append("'masters' must be a list.")
        else:
            for m in masters_list:
                mid = m.get("id")
                if not mid:
                    errors.append("A master entry is missing 'id'.")
                    continue
                if mid in declared_masters:
                    errors.append(f"Duplicate master id: '{mid}'")
                declared_masters.add(mid)
                mprompt = (m.get("image_prompt") or "").strip()
                mfile = ep_dir / (m.get("image_file") or f"masters/{mid}.jpg")
                if not mprompt and not mfile.exists():
                    errors.append(f"Master '{mid}' has neither existing file ({mfile.name}) nor 'image_prompt'.")
                if mprompt and not re.search(r"\bno (?:characters|people|humans|figures)\b|\bempty\b", mprompt, re.I):
                    warnings.append(f"Master '{mid}' prompt should explicitly specify 'empty ... with NO characters or people'.")
            if not pilot and len(masters_list) > 12:
                warnings.append(f"Many masters defined ({len(masters_list)}); recommend 6-8 reusable masters for strong visual cohesion.")

    shots = plan.get("shots", [])
    if not isinstance(shots, list) or not shots:
        errors.append("'shots' must be a non-empty list.")
        return errors, warnings, {}

    # 3. Shot-by-shot validation
    seen_ids: set[str] = set()
    total_words = 0
    est_total_sec = float(plan.get("lead_in_sec", 0.25))
    visual_counts: dict[str, int] = {}
    used_masters: set[str] = set()
    overlong_shots: list[str] = []
    missing_phonetics: list[str] = []
    slop_hits: list[str] = []
    overclaim_hits: list[str] = []
    single_char_hints: list[str] = []
    scene_image_owners: dict[str, str] = {}
    duplicate_scene_imgs: list[str] = []
    need_gen_count = 0

    # Collect all image_files that will be produced by shots/masters with image_prompt
    planned_images: set[str] = set()
    for m in masters_list if isinstance(masters_list, list) else []:
        if (m.get("image_prompt") or "").strip():
            planned_images.add((m.get("image_file") or f"masters/{m.get('id', '')}.jpg").replace("\\", "/"))
    for s in shots:
        if (s.get("image_prompt") or "").strip() and s.get("image_file"):
            planned_images.add(str(s["image_file"]).replace("\\", "/"))

    for idx, shot in enumerate(shots):
        sid = shot.get("id") or f"shot_{idx:03d}"
        if "id" not in shot:
            errors.append(f"Shot #{idx} is missing 'id'.")
        elif sid in seen_ids:
            errors.append(f"Duplicate shot id: '{sid}'")
        seen_ids.add(sid)

        vtype = shot.get("visual_type", "")
        visual_counts[vtype] = visual_counts.get(vtype, 0) + 1
        if vtype not in VALID_VISUAL_TYPES:
            errors.append(f"[{sid}] Unsupported visual_type '{vtype}' (allowed: {sorted(VALID_VISUAL_TYPES)})")

        # First-frame zero-black rule
        if idx == 0:
            if vtype != "title_scene":
                errors.append(f"[{sid}] Shot 0 must be visual_type='title_scene' (First Frame Title Card rule).")
            t_ov = shot.get("title_overlay")
            if not isinstance(t_ov, dict) or not t_ov.get("title"):
                errors.append(f"[{sid}] Shot 0 must include title_overlay with non-empty 'title'.")

        if shot.get("merged_into_prev") and idx == 0:
            errors.append(f"[{sid}] Shot 0 cannot have merged_into_prev=true.")

        # Narration & word budget
        narration = (shot.get("narration") or "").strip()
        tts_text = (shot.get("tts_text") or "").strip()
        if not narration:
            errors.append(f"[{sid}] Missing or empty 'narration'.")
        wc = count_words(narration)
        total_words += wc
        pad_after = float(shot.get("pad_after_sec", 0.35))
        est_shot_sec = max(wc / words_per_sec + pad_after, float(shot.get("min_dur_sec", 0.0)))
        est_total_sec += est_shot_sec

        if wc > 26:
            errors.append(f"[{sid}] Narration too long ({wc} words > 26 hard max); split into 2 shots for pacing.")
        elif wc > 20:
            overlong_shots.append(f"{sid}({wc}w)")
        elif wc < 5 and not pilot:
            warnings.append(f"[{sid}] Very short narration ({wc} words); verify intentional rapid cut.")

        # AI slop detection
        for pat in AI_SLOP_PATTERNS:
            m = re.search(pat, narration, re.I)
            if m:
                slop_hits.append(f"{sid}:'{m.group(0)}'")

        # Factual overclaim / absolutist claim detector (narration + stats_overlay)
        claim_blob = narration
        if isinstance(shot.get("stats_overlay"), dict):
            claim_blob += " " + " ".join(
                f"{it.get('num', '')} {it.get('label', '')}" for it in shot["stats_overlay"].get("items", [])
            )
        for pat in OVERCLAIM_PATTERNS:
            m = re.search(pat, claim_blob, re.I)
            if m:
                overclaim_hits.append(f"{sid}:'{m.group(0)}'")

        # Chinese proper-noun phonetic coverage check
        for term, suggested in CHINESE_PHONETIC_WATCHLIST.items():
            if re.search(rf"\b{re.escape(term)}\b", narration):
                if not tts_text:
                    missing_phonetics.append(f"{sid}('{term}' -> '{suggested}')")
                elif re.search(rf"\b{re.escape(term)}\b", tts_text):
                    missing_phonetics.append(f"{sid}('{term}' still unchanged in tts_text -> '{suggested}')")

        # Visual assets & master_plate closure
        mp = shot.get("master_plate")
        if mp:
            used_masters.add(mp)
            if not master_exists(ep_dir, mp, declared_masters):
                errors.append(f"[{sid}] References master_plate '{mp}' not found in masters/ or plan['masters'].")

        if vtype == "video_clip":
            if not shot.get("video_source"):
                errors.append(f"[{sid}] video_clip shot missing 'video_source'.")
        elif not shot.get("merged_into_prev"):
            img_rel = shot.get("image_file")
            if not img_rel:
                errors.append(f"[{sid}] Missing 'image_file'.")
            else:
                img_path = ep_dir / img_rel
                img_norm = str(img_rel).replace("\\", "/")
                if vtype == "scene":
                    if img_norm in scene_image_owners:
                        duplicate_scene_imgs.append(f"{sid}=={scene_image_owners[img_norm]}({img_norm})")
                    else:
                        scene_image_owners[img_norm] = sid
                prompt = (shot.get("image_prompt") or "").strip()
                if not img_path.exists() and not prompt and not shot.get("custom_anim_script") and img_norm not in planned_images:
                    errors.append(f"[{sid}] Image '{img_rel}' does not exist and no 'image_prompt' is provided.")
                if prompt and not img_path.exists():
                    need_gen_count += 1
                if prompt:
                    for pat in PROMPT_TEXT_RISK_PATTERNS:
                        if re.search(pat, prompt, re.I):
                            warnings.append(f"[{sid}] image_prompt may ask AI to render text (violates Zero AI Text rule).")
                            break
                    if mp and shot.get("use_character", True):
                        if not re.search(r"\bonly one\b|\bsingle\b|\bsolo\b|\bworkers\b|\bcrowd\b|\bvillagers\b|\bsoldiers\b", prompt, re.I):
                            single_char_hints.append(sid)

        if vtype == "scene_stats":
            so = shot.get("stats_overlay")
            if not isinstance(so, dict) or not so.get("items"):
                errors.append(f"[{sid}] scene_stats shot must define stats_overlay.items.")
            elif len(so["items"]) > 4:
                warnings.append(f"[{sid}] stats_overlay has {len(so['items'])} items; 3 items look cleanest at 1280x720.")

    # Finale check
    last_shot = shots[-1]
    if last_shot.get("visual_type") != "end_scene":
        warnings.append(f"Last shot '{last_shot.get('id')}' is '{last_shot.get('visual_type')}', recommend 'end_scene' with 'end_footer'.")
    elif not last_shot.get("end_footer"):
        warnings.append(f"Last shot '{last_shot.get('id')}' is missing 'end_footer'.")

    # Duration & pacing checks
    avg_shot_sec = est_total_sec / max(1, len(shots))
    if not pilot:
        if est_total_sec < min_sec:
            errors.append(
                f"Estimated duration {est_total_sec/60:.1f} min ({est_total_sec:.0f}s) is below long-form minimum {min_sec/60:.1f} min."
            )
        elif est_total_sec > max_sec:
            warnings.append(
                f"Estimated duration {est_total_sec/60:.1f} min ({est_total_sec:.0f}s) exceeds target {max_sec/60:.1f} min."
            )
        if avg_shot_sec > 5.8:
            warnings.append(f"Average shot pacing is slow ({avg_shot_sec:.2f}s/shot); recommend 4.0-5.5s/shot for YouTube retention.")

    if overlong_shots:
        warnings.append(f"Shots over 20 words ({len(overlong_shots)}): {', '.join(overlong_shots[:10])}")
    if missing_phonetics:
        warnings.append(f"Possible missing Chinese phonetic tts_text ({len(missing_phonetics)}): {', '.join(missing_phonetics[:10])}")
    if slop_hits:
        warnings.append(f"Anti-AI-slop phrase hits ({len(slop_hits)}): {', '.join(slop_hits[:10])}")
    if overclaim_hits:
        warnings.append(f"Factual overclaim/absolutism review ({len(overclaim_hits)}): {', '.join(overclaim_hits[:10])}")
    if duplicate_scene_imgs:
        warnings.append(f"Duplicate image_file reused across 'scene' shots ({len(duplicate_scene_imgs)}): {', '.join(duplicate_scene_imgs[:8])}")
    if single_char_hints:
        warnings.append(
            f"Single-character ComfyUI prompts without explicit 'ONLY ONE/single' guard ({len(single_char_hints)}): "
            f"{', '.join(single_char_hints[:10])}"
        )

    stats = {
        "episode_id": plan.get("episode_id"),
        "title": title,
        "title_len": len(title),
        "masters_declared": len(declared_masters),
        "masters_referenced": len(used_masters),
        "shots": len(shots),
        "shots_to_generate": need_gen_count,
        "total_words": total_words,
        "est_duration_sec": round(est_total_sec, 1),
        "avg_shot_sec": round(avg_shot_sec, 2),
        "visual_types": visual_counts,
    }
    return errors, warnings, stats


def main():
    parser = argparse.ArgumentParser(description="Validate Bronze & Jade script_plan.json before production")
    parser.add_argument("target", help="Episode directory or path to script_plan.json")
    parser.add_argument("--pilot", action="store_true", help="Pilot/short-episode mode (skip 8-19 min long-form duration check)")
    parser.add_argument("--min-sec", type=float, default=480.0, help="Minimum long-form estimated duration in seconds (default: 480 = 8m)")
    parser.add_argument("--max-sec", type=float, default=1140.0, help="Maximum long-form estimated duration in seconds (default: 1140 = 19m)")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures")
    args = parser.parse_args()

    ep_dir, plan_path = resolve_plan_path(args.target)
    errors, warnings, stats = validate(
        ep_dir,
        plan_path,
        pilot=args.pilot,
        min_sec=args.min_sec,
        max_sec=args.max_sec,
    )

    print("=== Bronze & Jade Script Plan Validator ===")
    print(f"File       : {plan_path}")
    if stats:
        print(f"Episode    : {stats['episode_id']} | Title ({stats['title_len']} chars): {stats['title']}")
        print(
            f"Scale      : {stats['shots']} shots | {stats['total_words']} words | "
            f"est {stats['est_duration_sec']/60:.1f} min ({stats['est_duration_sec']:.0f}s) | "
            f"avg {stats['avg_shot_sec']:.2f}s/shot"
        )
        print(
            f"Assets     : masters declared={stats['masters_declared']}, referenced={stats['masters_referenced']} | "
            f"pending ComfyUI/API renders={stats['shots_to_generate']}"
        )
        print(f"Visual Mix : {stats['visual_types']}")

    if errors:
        print(f"\n[ERRORS: {len(errors)}]")
        for e in errors:
            print(f"  - {e}")
    if warnings:
        print(f"\n[WARNINGS: {len(warnings)}]")
        for w in warnings:
            print(f"  - {w}")

    ok = (len(errors) == 0) and (not args.strict or len(warnings) == 0)
    print(f"\nVERDICT    : {'PASS' if ok else 'FAIL'}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
