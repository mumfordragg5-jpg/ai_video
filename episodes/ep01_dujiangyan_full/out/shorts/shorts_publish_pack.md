# Bronze & Jade · EP01 都江堰 3 条 Shorts 引流短视频宣发包

> **竖版成片规格**：`1080×1920`（9:16）、`30 fps`、`H.264 + AAC 44.1kHz 2ch`、全片保留原 16:9 画面零裁切（完整呈现单主角与三栏青铜数据卡）、环境同色虚化底幕、顶栏高对比悬念标题、底部引导观看正片 CTA、居中防遮挡竖版硬字幕 + 独立 `.srt`。

---

## Short #1：火烧水激劈开玉垒山（`49.73s` · `11.81 MB` · `-14.0 LUFS` · QC PASS）
- **视频文件**：[short01_fire_and_ice_rock.mp4](file:///D:/work_file/ai_video/ai_video/episodes/ep01_dujiangyan_full/out/shorts/short01_fire_and_ice_rock.mp4)
- **外挂字幕**：[short01_fire_and_ice_rock.srt](file:///D:/work_file/ai_video/ai_video/episodes/ep01_dujiangyan_full/out/shorts/short01_fire_and_ice_rock.srt)
- **抽帧质检条**：[qc_short01_fire_and_ice_rock_strip.jpg](file:///D:/work_file/ai_video/ai_video/episodes/ep01_dujiangyan_full/out/shorts/qc_short01_fire_and_ice_rock_strip.jpg)

### YouTube Shorts / TikTok 英文宣发
- **标题（74 字符）**：`How Ancient China Split a Solid Mountain 1,000 Years Before Gunpowder #shorts`
- **简介 / Caption**：
  ```text
  In 256 BC—1,000 years before gunpowder—Chinese engineer Li Bing carved a 20-meter-wide, 40-meter-deep channel through solid bedrock using only pine bonfires and freezing glacier water.

  Watch the full 16-minute engineering breakdown of Dujiangyan on Bronze & Jade!

  #AncientEngineering #Dujiangyan #HistoryOfEngineering #ChinaHistory #Shorts
  ```
- **置顶评论**：`8 years of burning bedrock all night and hurling glacier water at dawn—no explosives needed. Full 16-minute breakdown is linked above!`

---

## Short #2：河底埋“卧铁”反偷工减料（`49.97s` · `9.10 MB` · `-14.0 LUFS` · QC PASS）
- **视频文件**：[short02_buried_iron_bars.mp4](file:///D:/work_file/ai_video/ai_video/episodes/ep01_dujiangyan_full/out/shorts/short02_buried_iron_bars.mp4)
- **外挂字幕**：[short02_buried_iron_bars.srt](file:///D:/work_file/ai_video/ai_video/episodes/ep01_dujiangyan_full/out/shorts/short02_buried_iron_bars.srt)
- **抽帧质检条**：[qc_short02_buried_iron_bars_strip.jpg](file:///D:/work_file/ai_video/ai_video/episodes/ep01_dujiangyan_full/out/shorts/qc_short02_buried_iron_bars_strip.jpg)

### YouTube Shorts / TikTok 英文宣发
- **标题（77 字符）**：`The Ancient Anti-Cheating Trick That Kept a 2,280-Year-Old Machine Alive #shorts`
- **简介 / Caption**：
  ```text
  Most ancient canals silted up and collapsed over time. Dujiangyan kept operating for 2,280 years because engineers buried heavy iron bars (Wotie) beneath the riverbed: keep dredging until your shovel hits iron. No bar exposed, no approval.

  Watch the full 16-minute engineering breakdown on Bronze & Jade!

  #AncientEngineering #Dujiangyan #EngineeringGenius #HistoryFacts #Shorts
  ```
- **置顶评论**：`Would modern infrastructure last 2,000 years if contractors had to hit buried iron bars to pass inspection? Full 16-minute episode on the channel!`

---

## Short #3：2008 年 8.0 级汶川大地震考验（`52.63s` · `10.19 MB` · `-14.0 LUFS` · QC PASS）
- **视频文件**：[short03_2008_earthquake.mp4](file:///D:/work_file/ai_video/ai_video/episodes/ep01_dujiangyan_full/out/shorts/short03_2008_earthquake.mp4)
- **外挂字幕**：[short03_2008_earthquake.srt](file:///D:/work_file/ai_video/ai_video/episodes/ep01_dujiangyan_full/out/shorts/short03_2008_earthquake.srt)
- **抽帧质检条**：[qc_short03_2008_earthquake_strip.jpg](file:///D:/work_file/ai_video/ai_video/episodes/ep01_dujiangyan_full/out/shorts/qc_short03_2008_earthquake_strip.jpg)

### YouTube Shorts / TikTok 英文宣发
- **标题（79 字符）**：`An 8.0 Quake Hit 13 Miles Away — This 256 BC Damless System Survived #shorts`
- **简介 / Caption**：
  ```text
  On May 12, 2008, the Magnitude 8.0 Wenchuan earthquake struck just 21 km (13 miles) from Dujiangyan. Modern concrete towers collapsed—yet the core headworks of this 2,280-year-old damless irrigation system stayed standing, with only minor cracks on Yuzui quickly repaired.

  Watch the full 16-minute physics breakdown on Bronze & Jade!

  #Dujiangyan #AncientEngineering #EarthquakeEngineering #ChinaHistory #Shorts
  ```
- **置顶评论**：`No tall rigid dam holding back a mountain of water = nothing catastrophic to burst. Watch the full 16-minute breakdown linked on the channel!`

---

## 复用到后续所有期数的一键命令
本次同步沉淀了可复用管线脚本 [08_render_shorts.py](file:///D:/work_file/ai_video/ai_video/pipeline/08_render_shorts.py) 与 [render_shorts_overlay.cjs](file:///D:/work_file/ai_video/ai_video/pipeline/render_shorts_overlay.cjs)，后续每期长片完成后只需准备 `shorts_plan.json` 即可一键批量出竖版 Shorts：
```powershell
cd D:\work_file\ai_video\ai_video
.\.venv\Scripts\python.exe pipeline/08_render_shorts.py `
  --episode episodes/<ep_dir> `
  --config episodes/<ep_dir>/shorts_plan.json
```
