"""
Episode Scaffolding CLI:
Creates a ready-to-edit episode folder under `episodes/<episode_id>/` with standard subdirectories
and a clean `script_plan.json` template following the Bronze & Jade schema.

Usage:
  python pipeline/new_episode.py ep02_ancient_winter --title "How People Survived Winter in Ancient China" --year "1100 AD"
"""
import argparse
import json
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent


def create_episode(ep_id: str, title: str, year: str, subtitle: str):
    ep_dir = REPO_ROOT / "episodes" / ep_id
    for sub in ("masters", "frames", "out"):
        (ep_dir / sub).mkdir(parents=True, exist_ok=True)

    plan_path = ep_dir / "script_plan.json"
    if plan_path.exists():
        print(f"[SKIP] {plan_path} already exists.")
        return

    template = {
        "episode_id": ep_id,
        "channel": "BRONZE & JADE",
        "title": title,
        "fps": 30,
        "width": 1920,
        "height": 1080,
        "voice": "kokoro:am_michael",
        "kokoro_voice": "am_michael",
        "kokoro_speed": 1.12,
        "cosyvoice_speed": 1.08,
        "cover": {
            "year_text": year,
            "badge_text": subtitle.upper()[:16],
            "kicker_3x4": f"{year}  •  ANCIENT SURVIVAL",
            "title_3x4": ep_id.replace("_", " ").upper(),
            "sub_3x4": subtitle.upper(),
            "footer_3x4": title.upper()[:42]
        },
        "masters": [
            {
                "id": "m1_main_location",
                "image_file": "masters/m1_main_location.jpg",
                "image_prompt": "Wide establishing historical landscape matching the episode era and geography, empty background with NO characters or people."
            }
        ],
        "shots": [
            {
                "id": "s01_hook",
                "visual_type": "title_scene",
                "master_plate": "m1_main_location",
                "use_character": True,
                "image_file": "frames/s01_hook.jpg",
                "image_prompt": "Wide establishing scene matching m1_main_location with dramatic weather and the bamboo-hat stickman protagonist looking out over the scene.",
                "pad_after_sec": 0.30,
                "title_overlay": {
                    "kicker": f"BRONZE & JADE  •  ANCIENT HISTORY  •  {year}",
                    "title": title.split(":")[0][:18].upper(),
                    "subtitle": subtitle.upper()
                },
                "music_cue": {"type": "bell", "midi": 50, "offset_sec": 0.06, "gain": 0.22},
                "narration": "Replace with a sharp 15-word historical hook that sets time, place, and stakes immediately.",
                "tts_text": ""
            },
            {
                "id": "s02_scene_example",
                "visual_type": "scene",
                "master_plate": "m1_main_location",
                "use_character": True,
                "image_file": "frames/s02_scene_example.jpg",
                "image_prompt": "Same m1_main_location layout, showing the protagonist demonstrating the first key step.",
                "pad_after_sec": 0.22,
                "badge": {"top": year, "sub": "NORTHERN PLAINS", "accent": "#D97736"},
                "narration": "Keep each narration line concise so shots cut naturally every 3.5 to 5 seconds."
            },
            {
                "id": "s03_stats_overlay",
                "visual_type": "scene_stats",
                "image_file": "frames/s02_scene_example.jpg",
                "pad_after_sec": 0.25,
                "stats_overlay": {
                    "top": "KEY ENGINEERING SPECS",
                    "sub": f"{year}  •  HISTORICAL RECORD",
                    "items": [
                        {"num": "12 MO", "label": "SEASONING"},
                        {"num": "-25°C", "label": "WINTER LOW"},
                        {"num": "1 ROOM", "label": "HEATED CORE"}
                    ]
                },
                "narration": "Overlay clean engineering metrics directly over the live scene so visual continuity never breaks."
            }
        ]
    }
    plan_path.write_text(json.dumps(template, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Created new episode scaffold: {ep_dir}")
    print(f"Next: edit {plan_path}, add master plates in masters/, then run:")
    print(f"  .\\pipeline\\run_episode.ps1 episodes\\{ep_id}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create a new episode scaffold")
    parser.add_argument("episode_id", help="Directory slug, e.g. ep02_ancient_winter")
    parser.add_argument("--title", default="How People Survived Winter in Ancient China", help="Episode title")
    parser.add_argument("--year", default="1100 AD", help="Short era badge for cover & title card")
    parser.add_argument("--subtitle", default="NO COAL  •  NO GLASS", help="Short hook subtitle")
    args = parser.parse_args()
    create_episode(args.episode_id, args.title, args.year, args.subtitle)
