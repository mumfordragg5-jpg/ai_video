# EP03 Narrative Blueprint & Shot Outline (`ep03_yingxian_pagoda`)

- **Title (62 chars)**: `The 970-Year-Old Wooden Skyscraper That Survived 40 Earthquakes`
- **Target Scale**: 6 Chapters, **144 Shots**, ~1,850 words (~13.0 min estimated, ~13.5–14.5 min real CosyVoice 1.08×, Plan A clean podcast broadcast voice `-14.0 LUFS`).
- **Hero Protagonist**: Canonical Bronze & Jade Smiling Stickman (`assets_shared/character/protagonist_single.jpg`).
- **Flagship 30fps Custom Animation**: `pipeline/render_pagoda_seismic_anim.cjs` (`s067_seismic_anim` + `s068_seismic_anim_cont` over `masters/m7_pagoda_seismic_cutaway.jpg`) — Phase 1: Seismic ground waves hit → *dougong* friction dampers & hidden mezzanine X-braces flex and dissipate earthquake energy; Phase 2: 1935 mud-wall removal exposes 2nd-story shear vulnerability (`>50 CM LEAN`).

---

## Seven Anchor-First Empty Masters (`masters/m1`–`m7`)
1. `m1_pagoda_courtyard.jpg` — Iconic exterior of the octagonal 5-story wooden pagoda on its stone platform in a Shanxi temple yard (NO characters, NO text).
2. `m2_interior_buddha_hall.jpg` — Soaring ground-floor octagonal timber hall with concentric red-lacquered larch columns, beams, mud perimeter walls, and distant gilded Buddha (NO characters, NO text).
3. `m3_dougong_workshop.jpg` — 1056 AD master carpenter's workshop bench with interlocking pale larch mortise-and-tenon blocks, *dougong* brackets, mallet, and chisels (NO characters, NO text).
4. `m4_mezzanine_truss.jpg` — Secret hidden mezzanine floor (`暗层`) packed with massive diagonal timber X-braces, ring beams, and vertical columns in dusty shafts of light (NO characters, NO text).
5. `m5_upper_balcony_horizon.jpg` — High gallery balcony past sweeping curved tiled eaves looking out across the northern Shanxi basin and distant mountains (NO characters, NO text).
6. `m6_shanxi_seismic_valley.jpg` — Sweeping northern Shanxi fault-line basin with distant mud-brick town and the tall wooden pagoda silhouette rising above the plain (NO characters, NO text).
7. `m7_pagoda_seismic_cutaway.jpg` — Full-bleed flat 2D architectural vertical cross-section of the 9-level pagoda (stone base, 5 visible eaves + 4 hidden X-brace mezzanines, *dougong* layers, iron spire + chains; NO borders, NO text, NO arrows).

---

## Six-Chapter Retention Structure (144 Shots)
- **Chapter 1 (`ch01.json`, 22 shots, `s001`–`s022`) — Cold Open & The Impossible Wooden Tower (1056 AD)**:
  - Open on the 1305 AD earthquake leveling stone buildings while a 67.3-meter wooden tower bends and survives; contrast modern concrete/steel lifespan vs 970 years of larch timber; introduce Liao Dynasty 1056 AD Yingxian Pagoda and the core puzzle: *how did zero-nail wood beat 40 earthquakes and 200 artillery shells?*
- **Chapter 2 (`ch02.json`, 24 shots, `s023`–`s046`) — Act I: The Secret Inside the Walls (`明五暗四` Tube-in-Tube Skyscraper)**:
  - Reveal why 5 visible stories hide **4 secret mezzanine levels** (= 9 internal floors); break down the octagonal **24 outer + 8 inner = 32-column tube-in-tube skeleton**; explore the dark hidden X-brace ring trusses (`暗层`) that anticipated modern skyscrapers by 900 years; ground-floor clay shear walls & heavy stepped stone foundation.
- **Chapter 3 (`ch03.json`, 24 shots, `s047`–`s070`) — Act II: *Dougong* — The Zero-Nail Seismic Shock Absorber**:
  - Inside the 1056 AD carpenter's workshop: pure mortise-and-tenon (`sunmao`) larch joinery without iron nails; why rigid nails split wood under quake shear; reveal **54 distinct types (~480+ sets) of *dougong* brackets** acting as layered friction dampers; **Flagship 30fps Animation (`s067`+`s068`)** showing seismic waves absorbed by sliding brackets & X-braces, followed by `s069` efficiency/spec stats card.
- **Chapter 4 (`ch04.json`, 24 shots, `s071`–`s094`) — Act III: Lightning, Fire, 40 Quakes & 200 Artillery Shells**:
  - Why wooden towers usually die (lightning & fire): reveal the **10-meter cast-iron finial spire (*tacha*) + 8 iron chains** grounding lightning bolts for 970 years; dense dry Shanxi climate & massive resinous larch logs resisting rot; walk through the 1305 AD 7-day earthquake, M7.0 regional quakes (1626, 1683), and the jaw-dropping **1926 Warlord Battle** where 200+ artillery shells hit the tower and severed two columns—yet redundant load rings held it upright!
- **Chapter 5 (`ch05.json`, 25 shots, `s095`–`s119`) — Act IV: The 1935 Mistake That Nearly Killed It**:
  - **1933**: Liang Sicheng climbs the tower in awe, measuring every bracket and matching it to *Yingzao Fashi*;
  - **1935 Plot Twist**: Well-meaning local officials rip out the "ugly" ancient mud-brick shear walls (`夹泥墙`) on upper floors to install breezy sightseeing lattice doors;
  - **Structural Aftermath**: Without those shear walls, torsion concentrates brutally on the **2nd floor**—twisting massive columns over **50 centimeters out of plumb**! 40 earthquakes failed to topple it; one "helpful" renovation nearly did.
- **Chapter 6 (`ch06.json`, 25 shots, `s120`–`s144`) — Act V: The Modern Rescue Puzzle & Timeless Engineering Lesson**:
  - Inside today's conservation dilemma: 3D laser scans, finite-element ANSYS models, why engineers refuse to fully dismantle a 970-year-old mortise-and-tenon puzzle (`luogang` risks irreversible timber creep), and careful in-situ stabilization;
  - Connect EP01 (Dujiangyan bamboo flexibility) + EP02 (earth thermal mass) + EP03 (timber friction damping) as one unified philosophy: *work with nature's forces instead of fighting them rigidly*;
  - Tease **EP04** (the 2,200-year-old sealed tomb of China's First Emperor and its real mercury readings) & closing sunrise panorama.

## Three Planned Viral Shorts (`shorts_plan.json`)
1. `short01_zero_nails_dougong` — *Why Ancient China Built a 20-Story Skyscraper With Zero Iron Nails* (Act II *dougong* friction physics + 30fps animation)
2. `short02_200_artillery_shells` — *200 Artillery Shells Hit This 970-Year-Old Wooden Tower — It Refused to Fall* (Act III tube-in-tube redundancy + 1926 battle)
3. `short03_1935_renovation_mistake` — *40 Earthquakes Couldn't Break It — One 1935 Renovation Nearly Did* (Act IV Liang Sicheng → 1935 mud wall removal → 50 cm 2nd-floor lean twist!)
