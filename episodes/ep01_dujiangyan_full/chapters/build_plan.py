"""
Assemble `chapters/ch01.json .. ch07.json` + 8 Anchor-First `masters[]` into
the single source-of-truth `episodes/ep01_dujiangyan_full/script_plan.json`.
"""
import json
from pathlib import Path

EP_DIR = Path(__file__).resolve().parent.parent

MASTERS = [
    {
        "id": "m1_river_valley",
        "image_file": "masters/m1_river_valley.jpg",
        "image_prompt": "Wide establishing view of the Min River valley in Sichuan emerging from steep mountain gorges onto fertile plains with a small thatched village on the right bank, empty landscape with NO characters or people."
    },
    {
        "id": "m2_worksite_bank",
        "image_file": "masters/m2_worksite_bank.jpg",
        "image_prompt": "Ancient Chinese riverbank construction yard beside the rushing Min River, stacked woven bamboo cages, piles of grey river cobbles, and timber tripods along a gravel shore, empty worksite with NO characters or people."
    },
    {
        "id": "m3_cliff_face",
        "image_file": "masters/m3_cliff_face.jpg",
        "image_prompt": "Sheer forty-meter towering grey rock cliff face of Mount Yulei rising beside a narrow rocky riverbank and fast teal mountain river, soft overcast daylight, empty scene with NO characters or people."
    },
    {
        "id": "m4_chengdu_map",
        "image_file": "masters/m4_chengdu_map.jpg",
        "image_prompt": "Top-angled three-quarter view of an ancient Chinese wooden study table holding a hand-sculpted raised parchment-and-clay relief terrain map showing tall western mountain ridges dropping sharply onto a wide flat eastern river basin, soft warm neutral indoor daylight, NO text, NO letters, NO numbers, empty tabletop with NO characters or people."
    },
    {
        "id": "m5_feishayan_weir",
        "image_file": "masters/m5_feishayan_weir.jpg",
        "image_prompt": "Wide angled view of a low curving stone-and-cobble spillway weir separating a deeper narrow turquoise inner irrigation canal on the left from a wide shallow rocky pebble outer riverbed on the right, grassy ridge on the far left foreground, misty hills in the distance, soft overcast daylight, empty scene with NO characters, NO people, NO text."
    },
    {
        "id": "m6_winter_dredge",
        "image_file": "masters/m6_winter_dredge.jpg",
        "reference_images": ["masters/m2_worksite_bank.jpg"],
        "image_prompt": "Keep the exact hand-drawn black ink linework, warm earthy muted storybook texture, and authentic three-legged lashed wooden tripod (macha) design from image 1. Transform the riverbank into a drained dry winter riverbed dredging site: the entire left and foreground riverbed is completely dry exposed grey river cobbles, pebbles, and tan gravel shoals ready for digging; running diagonally along the right side stands a continuous curved temporary cofferdam wall made of tall lashed three-legged wooden tripods lined with woven bamboo mats and stone cages holding back shallow misty winter turquoise water on the far right; cool overcast pale winter daylight, empty scene with NO characters, NO people, NO text."
    },
    {
        "id": "m7_qin_granary",
        "image_file": "masters/m7_qin_granary.jpg",
        "image_prompt": "Wide establishing view of an ancient Warring States Chinese riverfront wooden granary complex with tiled pitched roofs, open timber courtyard dock along a calm turquoise canal, flat-bottom wooden cargo barges moored at the wooden pier, distant misty green hills, soft neutral daylight, empty harbor with NO characters, NO people, NO text."
    },
    {
        "id": "m8_modern_dujiangyan",
        "image_file": "masters/m8_modern_dujiangyan.jpg",
        "reference_images": ["../ep01_dujiangyan_pilot/frames/s13_modern_end.jpg"],
        "image_prompt": "Keep the exact sweeping mountain gorge, cliffs, river valley curve, and the exact long curved boat-shaped stone Fish Mouth dividing island levee in the center of the river with its side spillway from image 1. COMPLETELY REMOVE the stickman character and walking stick from the left cliff ledge so the left grassy bluff is a completely empty landscape with NO characters or people. Evolve the right bank and far horizon into modern-day Dujiangyan: replace the tiny ancient thatched huts with neat modern Sichuan tiled-roof town houses, lush vibrant emerald-green irrigated farmlands, straight tree-lined canals, and subtle distant pale modern city skyline silhouettes on the far horizon under soft neutral daylight. Empty vista with NO characters, NO people, NO text."
    }
]


def main():
    chapters_dir = EP_DIR / "chapters"
    all_shots = []
    for ch_path in sorted(chapters_dir.glob("ch*.json")):
        ch_shots = json.loads(ch_path.read_text(encoding="utf-8-sig"))
        print(f"Loaded {ch_path.name}: {len(ch_shots)} shots")
        all_shots.extend(ch_shots)

    # Tighten non-finale tail silences to v2.0 standard (0.22s; opening 0.30s; finale 1.10s)
    for idx, s in enumerate(all_shots):
        if idx == 0:
            s["pad_after_sec"] = 0.30
        elif idx == len(all_shots) - 1:
            s["pad_after_sec"] = 1.10
        else:
            s["pad_after_sec"] = min(float(s.get("pad_after_sec", 0.22)), 0.22)

    plan = {
        "episode_id": "ep01_dujiangyan_full",
        "channel": "BRONZE & JADE",
        "title": "The 2,280-Year-Old Machine That Still Feeds 10 Million People — Without a Dam",
        "fps": 30,
        "width": 1920,
        "height": 1080,
        "voice": "cosyvoice:Fun-CosyVoice3-0.5B",
        "kokoro_voice": "am_michael",
        "kokoro_speed": 1.12,
        "cosyvoice_speed": 1.08,
        "lead_in_sec": 0.25,
        "cover": {
            "year_text": "256 BC",
            "badge_text": "ZERO DAMS",
            "kicker_3x4": "256 BC  •  ANCIENT ENGINEERING",
            "title_3x4": "DUJIANGYAN",
            "sub_3x4": "ZERO DAMS · 2,280 YEARS",
            "footer_3x4": "STILL FEEDING 10 MILLION PEOPLE TODAY"
        },
        "masters": MASTERS,
        "shots": all_shots,
    }

    out_path = EP_DIR / "script_plan.json"
    out_path.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nBuilt {out_path} ({len(MASTERS)} masters, {len(all_shots)} shots)")


if __name__ == "__main__":
    main()
