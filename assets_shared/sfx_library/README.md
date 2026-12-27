# Shared CC0 Foley SFX Library (`assets_shared/sfx_library/`)

Place real recorded CC0 (public domain) `.wav` Foley samples here when producing full 12–20 minute episodes.
`pipeline/04_mix_audio.py` automatically loads any clip referenced in `shot.real_sfx` by filename stem:

```json
"real_sfx": [
  { "name": "fire_crackle_soft", "offset_sec": 0.2, "gain": 0.22 }
]
```

## Recommended Starter Pack (CC0 from Freesound / BBC / Sonniss)
- `river_flow_gentle.wav` — 柔和江流声（仅在极低音量 -28dB 铺底，绝不盖过旁白）
- `bonfire_crackle.wav` — 实录木柴噼啪声
- `water_splash_steam.wav` — 实录泼水与蒸汽声
- `stone_chisel.wav` — 实录铁凿敲石声
- `paper_turn.wav` — 实录翻页声
- `wind_canyon_soft.wav` — 实录轻风声

> **重要工程经验（血泪教训）**：切勿用数学白噪声滤波硬凑“江水/风雨声”，外放极易听成刺耳电流沙沙杂音。在未放入高质量实录 WAV 前，保持 `04_mix_audio.py` 默认的“纯净录音棚人声 + 极轻丝绒青铜和声 + 编钟/古筝点缀”即可获得极高听感。
