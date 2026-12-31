"""
Assemble `chapters/ch01.json .. ch06.json` + 7 Anchor-First `masters[]` into
the single source-of-truth `episodes/ep03_yingxian_pagoda/script_plan.json`.
"""
import json
from pathlib import Path

EP_DIR = Path(__file__).resolve().parent.parent

MASTERS = [
    {
        "id": "m1_pagoda_courtyard",
        "image_file": "masters/m1_pagoda_courtyard.jpg",
        "image_prompt": "Full-bleed wide establishing view of the monumental octagonal five-story Liao Dynasty Yingxian Wooden Pagoda rising tall from a two-tiered carved grey stone platform inside a wide paved temple courtyard in Shanxi: six tiers of dark grey sweeping upturned tiled eaves, deep red-lacquered wooden perimeter columns and intricate dark wooden bracket clusters beneath every eave, topped by a slender ten-meter dark cast-iron spire with eight iron chains running to the roof corners, crisp pale autumn sky with low temple courtyard walls on left and right, empty courtyard with NO characters, NO people, NO text, NO borders."
    },
    {
        "id": "m2_interior_buddha_hall",
        "image_file": "masters/m2_interior_buddha_hall.jpg",
        "image_prompt": "Full-bleed wide interior view inside the soaring octagonal ground-floor timber hall of an ancient Northern Chinese wooden pagoda: massive round red-lacquered larch columns arranged in concentric outer and inner octagonal rings resting on flat carved stone pedestals, heavy overhead horizontal wooden tie-beams and dense layered wooden bracket clusters supporting dark timber rafters, thick smooth plastered warm clay-and-brick perimeter infill walls between the outer pillars, a serene tall gilded seated Buddha statue visible deep in the center sanctuary, warm soft diffused daylight entering from tall wooden doorways, empty hall with NO characters, NO people, NO text, NO borders."
    },
    {
        "id": "m3_dougong_workshop",
        "image_file": "masters/m3_dougong_workshop.jpg",
        "image_prompt": "Full-bleed medium interior view inside an ancient eleventh-century Northern Chinese master carpenter's timber workshop: sturdy rough-hewn solid wooden workbenches laid out neatly with precision-carved pale golden larch mortise-and-tenon blocks, a partially assembled multi-tiered interlocking wooden bracket cluster in the center, wooden mallets, iron chisels, wood shavings, and bamboo measuring rules, warm muted mud-and-timber walls with soft natural daylight streaming through a wooden lattice workshop window, empty workshop with NO characters, NO people, NO text, NO borders."
    },
    {
        "id": "m4_mezzanine_truss",
        "image_file": "masters/m4_mezzanine_truss.jpg",
        "image_prompt": "Full-bleed dramatic interior view inside a completely ENCLOSED dark windowless attic-like hidden timber truss floor inside an ancient wooden pagoda (NO open sky, NO balconies, solid dark wooden plank outer walls enclosing the room): the entire low-ceiling interior space is tightly packed wall-to-wall with giant thick crossing diagonal wooden X-braces (huge timber X beams crisscrossing between heavy vertical red-brown larch columns), thick horizontal timber tie-beams, and stacked wooden brackets locked tightly together like the ribbed wooden hull of an ancient ship, lit only by two narrow warm shafts of dusty golden light peeking through tiny wall slits, empty shadowy wooden truss chamber with NO characters, NO people, NO text, NO borders."
    },
    {
        "id": "m5_upper_balcony_horizon",
        "image_file": "masters/m5_upper_balcony_horizon.jpg",
        "image_prompt": "Full-bleed high-altitude panoramic view standing on the outer carved wooden gallery walkway of an ancient Chinese wooden pagoda sixty meters in the air: dark sweeping upturned tiled eaves and intricate stacked wooden brackets framing the upper foreground left, carved dark timber railing along the lower edge, looking far out across a vast flat northern Shanxi plain dotted with tiny historic grey-roofed town houses and distant pale rugged loess mountains beneath a crisp wide pale-blue sky, empty balcony with NO characters, NO people, NO text, NO borders."
    },
    {
        "id": "m6_shanxi_seismic_valley",
        "image_file": "masters/m6_shanxi_seismic_valley.jpg",
        "image_prompt": "Full-bleed wide sweeping panoramic landscape of the northern Shanxi basin in autumn: a winding pale dirt road crossing dry golden plains toward a cluster of modest low grey-roofed mud-brick town houses in the mid-distance, with the iconic tall slender silhouette of the five-story octagonal wooden pagoda rising dramatically high above the entire plain against rugged distant fault-line mountain ridges under a vast muted slate-and-parchment sky, empty landscape with NO characters, NO people, NO text, NO borders."
    },
    {
        "id": "m7_pagoda_seismic_cutaway",
        "image_file": "masters/m7_pagoda_seismic_cutaway.jpg",
        "image_prompt": "Full-bleed clean flat 2D hand-drawn architectural CROSS-SECTION CUTAWAY diagram (sliced straight down the center so the entire front half of the walls is REMOVED exposing the hollow indoor rooms and internal wooden skeleton!) of the tall five-story octagonal Yingxian Wooden Pagoda centered vertically on a warm pale cream parchment background with NO borders: at the bottom rests a broad grey stone masonry foundation platform; rising vertically in the center is the open cross-section of the tapered pagoda showing FIVE tall hollow cream-lit interior Buddha halls stacked vertically with sweeping grey tiled eaves jutting out on left and right, separated cleanly by FOUR narrow darker structural mezzanine bands packed visibly with crisp diagonal wooden X-braces; inside every floor, clean vertical outer and inner red-brown wooden columns stand clearly visible supporting thick horizontal floor beams and stacked wooden bracket clusters under every eave, topped by a slender dark iron finial spire and chains; crisp uniform black ink architectural section outlines, muted flat cel-shading, completely empty interior cutaway diagram with NO characters, NO people, NO text, NO letters, NO numbers, NO arrows."
    }
]


def main():
    chapters_dir = EP_DIR / "chapters"
    all_shots = []
    for ch_path in sorted(chapters_dir.glob("ch*.json")):
        ch_shots = json.loads(ch_path.read_text(encoding="utf-8-sig"))
        print(f"Loaded {ch_path.name}: {len(ch_shots)} shots")
        all_shots.extend(ch_shots)

    plan = {
        "episode_id": "ep03_yingxian_pagoda",
        "channel": "BRONZE & JADE",
        "title": "The 970-Year-Old Wooden Skyscraper That Survived 40 Earthquakes",
        "fps": 30,
        "width": 1920,
        "height": 1080,
        "voice": "cosyvoice:Fun-CosyVoice3-0.5B",
        "kokoro_voice": "am_michael",
        "kokoro_speed": 1.12,
        "cosyvoice_speed": 1.08,
        "lead_in_sec": 0.25,
        "cover": {
            "year_text": "1056 AD",
            "badge_text": "ZERO NAILS • 40 QUAKES",
            "kicker_3x4": "1056 AD  •  ANCIENT ENGINEERING",
            "title_3x4": "WOODEN SKYSCRAPER",
            "sub_3x4": "67.3M · 0 NAILS · 40 QUAKES",
            "footer_3x4": "WHY 970-YEAR-OLD WOOD OUTLIVED STONE"
        },
        "masters": MASTERS,
        "shots": all_shots,
    }

    out_path = EP_DIR / "script_plan.json"
    out_path.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nBuilt {out_path} ({len(MASTERS)} masters, {len(all_shots)} shots)")


if __name__ == "__main__":
    main()
