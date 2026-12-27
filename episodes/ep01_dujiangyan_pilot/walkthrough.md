# 成片交付与发布报告：《都江堰 · 256 BC 无坝水力引擎》（Pilot Demo）

- **成片路径**：[out/final_pilot.mp4](out/final_pilot.mp4)
- **YouTube 16:9 封面**：[out/cover_16x9.jpg](out/cover_16x9.jpg)
- **3:4 黄金安全区封面**：[out/cover_3x4.jpg](out/cover_3x4.jpg)
- **自动抽帧质检拼图**：[out/qc_contact_sheet.jpg](out/qc_contact_sheet.jpg)
- **YouTube 简介与章节时间戳**：[youtube_desc.txt](youtube_desc.txt)
- **规格**：1280×720 · 30fps · H.264 · AAC 192kbps 44.1kHz Stereo · 95.67s（2,870 帧）· ~16.9 MB
- **质检状态**：**PASS v3**
  - 首帧满幅标题卡零黑屏；
  - 3 组母场景（岷江谷地、乱石滩工地、玉垒山崖壁）跨昼夜/天气强一致；
  - Kokoro-82M `am_michael @ 1.12x` 旁白经 `tts_text` 专名发音校验通过；
  - 纯净录音棚人声绝对主导，零白噪声杂音，配极轻青铜暖和声与章节编钟/古筝点缀；
  - 0:29–0:45 升级为同一手绘鱼嘴图上的 30fps 连续流场动态演示（概览 → 枯水 60% 内流 → 洪水 60% 外排 + 80% 排沙），自然衔接 3D 流体高潮片段；1:14–1:21 改为实景推近叠加三联青铜金指标条，彻底消除画面割裂感。

## 一键重跑命令

```powershell
# 全流程重跑（含离线配音）
powershell -ExecutionPolicy Bypass -File .\pipeline\run_episode.ps1 episodes\ep01_dujiangyan_pilot

# 仅改画面/混音时跳过配音秒级重压 + 自动质检
powershell -ExecutionPolicy Bypass -File .\pipeline\run_episode.ps1 episodes\ep01_dujiangyan_pilot -SkipTTS
```
