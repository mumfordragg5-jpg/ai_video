# EP02 Outline · How People Survived -30°C Winters in Ancient China (No Coal, No Glass)

> **Target Scale (v2.0 High-Retention Standard)**:
> - **Canvas**: Native `1920×1080 @ 30fps`, `cosyvoice_speed: 1.08`, `pad_after_sec: 0.22`
> - **Shots**: **144 shots** across **6 Chapters** (~1,950 words, avg **13.5 words/shot**, est. **~12.2 minutes / ~5.1s per shot**)
> - **Protagonist**: New canonical Bronze-and-Jade Conical Hat Smiling Stickman (`assets_shared/character/protagonist_single.jpg`)
> - **Flagship Visual Moat**: Dedicated **30fps native 1080p Canvas thermodynamics animation** (`pipeline/render_kang_anim.cjs`) on `m7_kang_cross_section.jpg` (Shots `s036`–`s037`) showing evening cooking fire → winding brick flues (*huolong*) → masonry heat battery glowing 35°C–40°C overnight!

---

## 7 Anchor-First Empty Master Scenes (`masters[]`)
1. `m1_winter_courtyard`: South-facing Northern Chinese rural rammed-earth & timber courtyard house (wooden lattice south windows, solid windowless north earth wall, left firewood shed, right bare persimmon tree, flat dirt yard, distant pale hills).
2. `m2_kang_interior`: Rural Northern Chinese bedroom/living interior with a wide raised adobe-brick *Kang* sleeping platform beneath the south wooden lattice window, connected on the left to a low mud-brick cooking stove (*zaotai*), small low wooden table on the *kang*, exposed timber rafters.
3. `m3_window_workshop`: Interior angle close to a traditional carved wooden lattice window (*chuangge*) beside a rustic wooden workbench holding paper sheets, brush, and ceramic paste bowl, winter light diffusing softly through translucent paper.
4. `m4_root_cellar`: Deep underground earthen root cellar (*jiao*) with a wooden ladder descending from a timber trapdoor above, lined with tall glazed ceramic fermentation crocks and woven willow baskets packed with winter cabbages and radishes on dry straw.
5. `m5_charcoal_hearth`: Small enclosed timber-and-mud bedroom at night with a low clay charcoal brazier (*huopen*) sitting on a flat stone hearth slab in the center, tightly sealed lattice window, heavy quilted door curtain on the side.
6. `m6_frozen_village_path`: Expansive northern Chinese winter riverbank and village lane flanked by dried pale reed marshes along a frozen stream, bare willow trees, and distant low mud-brick cottages under a vast cold winter sky.
7. `m7_kang_cross_section`: Clean hand-drawn 2D architectural cross-section cutaway of a Northern Chinese *Kang* bed-stove (left kitchen cooking pot over firebox → winding horizontal brick flues beneath a thick raised sleeping platform → tall vertical brick chimney on the far right, ZERO text/letters/numbers).

---

## 6-Chapter Beat Breakdown (144 Shots)

| Chapter | Shot IDs | Shots | Est. Time | Narrative Focus & Open Loop |
|---|---|---:|---:|---|
| **Ch1 · Hook & The -30°C Trap** | `s001`–`s022` | 22 | ~1m50s | Frame-1 Hero Title (`-30°C / NO COAL • NO GLASS`); Siberian winds plunging rural Northern China to -20°C/-30°C; Kaifeng burned coal, rural villages had none; why "just layer clothes" fails; October countdown begins. |
| **Ch2 · The Thermal Battery (*Kang*)** | `s023`–`s046` | 24 | ~2m00s | South-facing solar layout + windowless thick north mud wall; building the *kang* from mud-brick flues; **30fps `render_kang_anim.cjs` cutaway animation (`s036`–`s037`)** comparing 36–64% *kang* vs 10–20% European hearth; 35–40°C bed all night from dinner's smoke. Open loop: what happens when wind hits paper windows? |
| **Ch3 · Paper Windows Against Wind** | `s047`–`s069` | 23 | ~1m55s | Window glass didn't replace paper in ordinary homes until the 20th century; harvesting & making long-fiber mulberry bark paper (*chuangzhi*); oiling with tung oil/fat; double-layer lattice micro-air pockets + autumn re-pasting ritual + quilted door curtains. Open loop: sealing the room keeps wind out—and invites an invisible killer. |
| **Ch4 · Fuel & The Silent Killer** | `s070`–`s094` | 25 | ~2m05s | Stockpiling millet, wheat & sorghum stalks before frost; why open charcoal braziers (*huopen*) in sealed paper rooms produced deadly odorless carbon monoxide; the finger-wide ventilation crack habit; Song Dynasty's brilliant safe hack: copper *tangpozi* hot-water flasks ("hot-water wife") & brass hand warmers. Open loop: staying warm indoors works—until you step outside. |
| **Ch5 · Clothes Before Cotton & Food Ledger** | `s095`–`s119` | 25 | ~2m05s | Before the Song–Yuan cotton boom: why coarse hemp (*ma*) leaked heat; silk floss (*mian*) & fur vs sheepskin & dried reed/cattail fluff (*luhua*); 6th-century *Qimin Yaoshu* calorie system: deep frost-free root cellars (*jiao*), stoneware *suancai* fermentation vats, and frozen outdoor larders. Open loop: even prepared families faced three deadly winter traps. |
| **Ch6 · Three Traps & The Spring Thaw** | `s120`–`s144` | 25 | ~2m10s | Trap 1: wet straw/cloth shoes & frostbite; Trap 2: soot-choked *kang* flues backing smoke into bedrooms; Trap 3: late-March false spring when grain cellars hit bottom; Qingming thaw arrives; closing takeaway on capturing every stray calorie of sun, smoke, and harvest (`end_scene`). |

---

## 3 Pre-Planned Shorts Hooks (For `08_render_shorts.py` with Dedicated 3s Voiced Hooks)
1. **Short #1 (The Thermal Battery Bed)**: *"How did ancient Chinese farmers sleep on a 40°C heated bed using zero coal or electricity?"* (`s030`–`s041`, featuring the 30fps *Kang* cutaway animation!)
2. **Short #2 (Why Paper Windows Beat Early Glass)**: *"For over a thousand years, northern China survived -30°C blizzards behind paper windows. Here's why they didn't freeze."* (`s047`–`s061`)
3. **Short #3 (The Silent Winter Killer & The 'Hot-Water Wife')**: *"Sealing your house against -30°C blizzards could kill your whole family overnight—until Song Dynasty engineers found a clever workaround."* (`s077`–`s091`)
