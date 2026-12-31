"""
Assemble `chapters/ch01.json .. ch06.json` + 7 Anchor-First `masters[]` into
the single source-of-truth `episodes/ep02_ancient_winter/script_plan.json`.
"""
import json
from pathlib import Path

EP_DIR = Path(__file__).resolve().parent.parent

MASTERS = [
    {
        "id": "m1_winter_courtyard",
        "image_file": "masters/m1_winter_courtyard.jpg",
        "image_prompt": "Wide establishing view of a Northern Chinese Song Dynasty rural rammed-earth and timber courtyard house facing south: tiled pitched main roof with wooden lattice windows along the south facade, thick solid windowless mud-brick side and rear walls, open wooden firewood shed on the left, bare leafless persimmon tree on the right, flat packed-earth yard in the foreground, distant pale rolling hills under soft overcast late-autumn daylight, empty courtyard with NO characters, NO people, NO text."
    },
    {
        "id": "m2_kang_interior",
        "image_file": "masters/m2_kang_interior.jpg",
        "image_prompt": "Wide interior view of a traditional Northern Chinese rural clay-and-timber home: along the sunny right wall sits a wide raised adobe-brick sleeping platform covered with woven reed mats and a low wooden tea table beneath wooden lattice paper windows; directly attached to the left end of the brick bed stands a low mud-brick cooking stove with a round iron wok; exposed rustic wooden ceiling beams above, clean swept earth floor in the foreground, soft neutral daylight, empty room with NO characters, NO people, NO text."
    },
    {
        "id": "m3_window_workshop",
        "image_file": "masters/m3_window_workshop.jpg",
        "image_prompt": "Medium interior view beside a traditional Northern Chinese carved wooden lattice window covered in translucent cream paper, next to a rustic solid wooden workbench holding neat unrolled paper sheets, ceramic bowls, and woodworking tools, warm muted clay wall beside the window, soft diffused pale daylight streaming through the lattice grid, empty workshop corner with NO characters, NO people, NO text."
    },
    {
        "id": "m4_root_cellar",
        "image_file": "masters/m4_root_cellar.jpg",
        "image_prompt": "Full-bleed edge-to-edge wide interior view inside a deep underground Northern Chinese earthen root cellar dug below the frost line, filling the entire 16:9 frame with NO white borders and NO margins: hand-carved packed yellow-clay earthen walls and sturdy timber roof beams, a tall steep wooden ladder climbing all the way up into a square wooden trapdoor in the dark earthen ceiling, rows of tall sealed glazed brown stoneware crocks with flat lids along the left earth wall, and woven willow baskets packed with fresh green napa cabbages and white radishes on dry yellow straw along the right wall, warm glowing oil lantern hanging on a wooden post, empty cellar with NO characters, NO people, NO text."
    },
    {
        "id": "m5_charcoal_hearth",
        "image_file": "masters/m5_charcoal_hearth.jpg",
        "image_prompt": "Medium interior view of a small enclosed Northern Chinese timber-and-mud bedroom at night: in the center rests a low unglazed clay charcoal brazier on a flat grey hearth stone slab, tightly shut wooden lattice paper window on the back wall, thick hanging dark felt door curtain on the right side, high raised wooden door threshold beam at floor level, dim atmospheric lantern light, empty room with NO characters, NO people, NO text."
    },
    {
        "id": "m6_frozen_village_path",
        "image_file": "masters/m6_frozen_village_path.jpg",
        "image_prompt": "Wide panoramic landscape of a Northern Chinese winter village dirt lane winding beside a pale shallow northern river bordered by tall dried golden-tan marsh reeds and bare willow trees, a cluster of low rammed-earth cottages with tiled roofs and slender clay chimneys nestled in the mid-distance against pale rolling winter hills under a vast muted grey-blue sky, empty quiet landscape with NO characters, NO people, NO text."
    },
    {
        "id": "m7_kang_cross_section",
        "image_file": "masters/m7_kang_cross_section.jpg",
        "image_prompt": "Full-bleed clean 2D flat hand-drawn architectural cutaway cross-section diagram of a traditional Northern Chinese Kang heated bed-stove system on warm pale cream parchment background with NO borders: on the far left sits a brick kitchen cooking stove with a round black iron wok on top and an arched firebox opening at the bottom; connected directly to the right stretches a long raised brick sleeping bed cutaway seen from the side—clearly showing a solid flat clay sleeping platform on top with a neat rolled blue quilted blanket and straw mat resting on the bed surface, while the cutaway interior underneath the top slab reveals hollow dark horizontal flue tunnels divided by neat staggered rows of terracotta brick baffle pillars; on the far right the flue tunnel connects seamlessly into the base of a tall vertical brick chimney rising past a grey tiled roof eave; crisp uniform black ink outlines, flat muted cel-shading, completely empty diagram with NO characters, NO people, NO text, NO letters, NO numbers, NO arrows."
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
        "episode_id": "ep02_ancient_winter",
        "channel": "BRONZE & JADE",
        "title": "How People Survived -30°C Winters in Ancient China (No Coal, No Glass)",
        "fps": 30,
        "width": 1920,
        "height": 1080,
        "voice": "cosyvoice:Fun-CosyVoice3-0.5B",
        "kokoro_voice": "am_michael",
        "kokoro_speed": 1.12,
        "cosyvoice_speed": 1.08,
        "lead_in_sec": 0.25,
        "cover": {
            "year_text": "-30°C",
            "badge_text": "NO COAL • NO GLASS",
            "kicker_3x4": "1100 AD  •  ANCIENT SURVIVAL",
            "title_3x4": "ANCIENT WINTER",
            "sub_3x4": "-30°C · NO COAL · NO GLASS",
            "footer_3x4": "HOW PAPER & MUD BEAT SIBERIAN WINDS"
        },
        "masters": MASTERS,
        "shots": all_shots,
    }

    out_path = EP_DIR / "script_plan.json"
    out_path.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nBuilt {out_path} ({len(MASTERS)} masters, {len(all_shots)} shots)")


if __name__ == "__main__":
    main()
