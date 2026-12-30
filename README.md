# Bronze & Jade · 英文古代历史与工程自动化视频生产仓库

> **定位**：面向 YouTube 出海的无出镜英文长视频频道（古代历史 · 古代生存 · 古代工程黑科技）  
> **核心视觉范式**：借鉴百万爆款频道 *The Shelter Log* 的 **「原创极简火柴人 IP + 母场景多图参考强一致 2D 手绘分镜 + 连续动态工程原理图 + 硬核 3D 高潮片段 + 播客级纯净叙事音轨」**，绕开慢速易穿帮的写实 AI 视频拼接，以极低算力稳定产出高留存、稳过 YPP 变现的原创科普视频。

---

## 一、明天在另一台电脑 `clone` 后：直接看效果（无需装任何依赖）

本仓库已直接附带首条跑通的 **都江堰 95 秒完整样片与双封面**，拉取后可直接双击播放验收：

```powershell
git clone https://github.com/mumfordragg5-jpg/ai_video.git
cd ai_video

# 1. 直接观看最终样片（1280x720 30fps, 95.67s, 含 2D 一致分镜 + 30fps 连续鱼嘴流场动画 + 3D 片段）
start episodes\ep01_dujiangyan_pilot\out\final_pilot.mp4

# 2. 查看 16:9 YouTube 封面与 3:4 黄金安全区封面
start episodes\ep01_dujiangyan_pilot\out\cover_16x9.jpg
start episodes\ep01_dujiangyan_pilot\out\cover_3x4.jpg

# 3. 查看全套抽帧质检图集与样片报告
code episodes\ep01_dujiangyan_pilot\walkthrough.md
```

---

## 二、5 分钟一键配齐环境并本地重跑整条流水线

前置要求：Windows 10/11，已安装 `Python 3.11+`、`Node.js 20+`、`FFmpeg`（加入 PATH）和 `Edge/Chrome`。

```powershell
# 1. 一键安装 Python 依赖、Node 工具链 (playwright-core/three) 并自动下载 Kokoro-82M 离线配音模型 (~115MB)
powershell -ExecutionPolicy Bypass -File .\setup_env.ps1

# 2. 全链路一键重跑都江堰样片（配音 -> 混音 -> 叠层/30fps连续水流动画/双封面 -> 合成 -> 自动质检）
powershell -ExecutionPolicy Bypass -File .\pipeline\run_episode.ps1 episodes\ep01_dujiangyan_pilot

# 3. 如果只改了画面/动画/混音，跳过配音秒级重压：
powershell -ExecutionPolicy Bypass -File .\pipeline\run_episode.ps1 episodes\ep01_dujiangyan_pilot -SkipTTS
```

### 使用本机 CosyVoice 生成英文旁白

如果已经有本地 CosyVoice 模型，可以替换 Kokoro。CosyVoice 模型只需加载一次，
每个镜头仍会生成独立 WAV，并继续由 `storyboard.json` 控制画面时间轴。

```powershell
$env:PATH = "$PWD\.venv\Scripts;D:\ffmpeg\ffmpeg-8.1.1-full_build-shared\bin;$env:PATH"
$cosy = "D:\work_doc\open_resource\CosyVoice"

powershell -ExecutionPolicy Bypass -File .\pipeline\run_episode.ps1 `
  episodes\ep01_dujiangyan_pilot `
  -TTSBackend cosyvoice `
  -CosyVoiceRoot $cosy `
  -CosyVoiceModelDir "$cosy\pretrained_models\Fun-CosyVoice3-0.5B" `
  -CosyVoicePromptWav "$cosy\voice-my-women-English.mp3" `
  -OutName final_cosyvoice.mp4 `
  -WithSubtitles
```

加上 `-WithSubtitles` 后，流水线会在保留无字幕原片 `out/final_cosyvoice.mp4` 的同时，自动输出 `out/final_cosyvoice.srt` 和烧录字幕版 `out/final_cosyvoice_subtitled.mp4`（含针对底部统计条与页脚的自动防遮挡避让），并分别执行自动 QC。如需单独重烧字幕，可直接运行 `pipeline/07_subtitles.py`。

这条命令会先生成旁白和时间轴，再混音、渲染并执行 QC。只想重做旁白时，
单独运行 `01_tts_align.py`，参数为 `--tts-backend cosyvoice` 和上面的三条路径参数。

本机 CosyVoice3 输出是 24000 Hz，流水线会自动重采样到混音所需的 44100 Hz。
CosyVoice 语速可在 `script_plan.json` 中通过 `cosyvoice_speed` 单独设置，默认是 `1.0`。
如果显存或驱动不适合半精度，可在总装命令中增加 `-CosyVoiceFP32`。

> 详细 5060 Ti 工作站配置见 [SETUP_5060Ti.md](SETUP_5060Ti.md)，完整项目规划见 [PLAN.md](PLAN.md)，**硬性质量标准与避坑总纲（v2.0）** 见 [docs/PRODUCTION_STANDARDS.md](docs/PRODUCTION_STANDARDS.md)，**端到端全流程 SOP** 见 [docs/END_TO_END_WORKFLOW.md](docs/END_TO_END_WORKFLOW.md)，基础协议速查见 [docs/PIPELINE_GUIDE.md](docs/PIPELINE_GUIDE.md)。

---

## 三、仓库目录结构

```text
ai_video/
├─ README.md                        # 本文件：快速上手与验收指引
├─ PLAN.md                          # 频道定位、视觉范式升级规划、成本账本与变现路线
├─ SETUP_5060Ti.md                  # RTX 5060 Ti 工作站一键部署与可选本地加速指南
├─ DELIVERY_REPORTS_INDEX.md        # 频道全期交付总索引表
├─ setup_env.ps1                    # 新机一键环境初始化脚本
├─ requirements.txt                 # Python 依赖清单
├─ .tools/                          # 轻量前端渲染工具链 (playwright-core + three；模型自动下载至此)
├─ assets_shared/
│  ├─ branding/                     # @BronzeAndJade 频道官方视觉包（头像/2560×1440横幅/水印/Studio配置手册）
│  ├─ character/protagonist_single.jpg # 频道永久原创 IP：青铜回纹斗笠镶翡翠玉璧火柴人单人设定卡（含 EP01 旧版备份）
│  └─ sfx_library/                  # 真实录制的 CC0 Foley 音效库目录与规范
├─ pipeline/                        # 可复用全自动生产流水线（零硬编码路径）
│  ├─ new_episode.py                # 一键创建新期目录与 script_plan.json 模板
│  ├─ 01_tts_align.py               # Audio-First 离线 Kokoro-82M 配音 + 专名注音 + 自动生成时间轴
│  ├─ 02_gen_images_api.py          # 多图参考批量生图器（支持本地 ComfyUI 双模型离线出图 / Gemini / OpenAI / Contact Sheet）
│  ├─ 04_mix_audio.py               # 播客级纯净人声 + 低频青铜氛围 + 章节音乐/实录 SFX 混音
│  ├─ 05_assemble_video.py          # 总装引擎（静帧 + 连续 2D 动画 + 3D 视频段 + 双封面）
│  ├─ 06_qc_check.py                # 自动化质检（音画同步、第 1 帧防黑屏检测、12 格抽帧拼图）
│  ├─ 07_subtitles.py               # SRT + 布局自适应 ASS 字幕生成与烧录（支持单次 Lanczos 1080p 上采样 + 原生矢量字幕）
│  ├─ 08_render_shorts.py           # 9:16 竖版 Shorts 批量切片器（零裁切 16:9 舞台 + 重映射竖版字幕 + 4帧质检条）
│  ├─ render_overlays.cjs           # 零错字标题卡 / 左上角地标徽章 / 实景底部指标条 / 双封面渲染器
│  ├─ render_shorts_overlay.cjs     # 1080×1920 透明 RGBA Shorts 悬念顶栏 + 青铜边框 + 底部正片引流 CTA 渲染器
│  ├─ render_yuzui_anim.cjs         # 30fps 连续手绘鱼嘴动态分水演示（概览 -> 枯水 -> 洪水排沙）
│  ├─ validate_plan.py              # script_plan.json 严格剧本与分镜规范校验器
│  ├─ prepare_composites.py         # 白底角色高精度抠图合成与电影景别裁切工具
│  └─ run_episode.ps1               # 单期一键全流程总控脚本
├─ demos/
│  └─ dujiangyan_3d/                # Three.js 纯代码 3D 都江堰流体演示（10s 样片 + 完整源码）
├─ episodes/
│  ├─ ep01_dujiangyan_pilot/        # 首条跑通样片（母图、分镜、脚本、封面、成片、YouTube 文案）
│  └─ ep01_dujiangyan_full/         # 首条 17:49 完整长片（152 镜、双封面、3 条 9:16 Shorts、完整宣发交付报告）
└─ docs/
   ├─ competition_report.md         # YouTube 英文中国历史赛道 32 频道竞品验证报告
   ├─ PRODUCTION_STANDARDS.md       # 硬性制作质量标准与防坑总纲（响度/史实/运镜/1080p/Shorts/账号隔离）
   ├─ END_TO_END_WORKFLOW.md        # 端到端完整制作流程 SOP（离线生图 / CosyVoice / 1080p 上传母版 / Shorts / Git 规范）
   └─ PIPELINE_GUIDE.md             # 工业化制作基础协议速查（剧本 Schema、生图一致法、避坑）
```

---

## 四、新建下一期（例如 15 分钟正式长片）

```powershell
# 1. 创建新期骨架
python pipeline/new_episode.py ep02_ancient_winter --title "How People Survived Winter in Ancient China" --year "1100 AD" --subtitle "NO COAL • NO GLASS"

# 2. 在 script_plan.json 中填写 masters（6-8 张空景母图）与 shots 分镜提示词
# 3A. 本地 RTX 5060 Ti ComfyUI 离线零费用出图（推荐，先自动生成母图再双图参考批量出分镜，热态 ~10.6s/张）
.\.venv\Scripts\python.exe pipeline\02_gen_images_api.py episodes\ep02_ancient_winter --backend comfyui --auto-start-comfyui
# （如需局部重刷某几个穿帮镜头并换种子：）
.\.venv\Scripts\python.exe pipeline\02_gen_images_api.py episodes\ep02_ancient_winter --backend comfyui --shots s08,s14 --seed 999

# 3B. 或使用云端 API 批量多图参考出图
$env:GEMINI_API_KEY = "<YOUR_KEY>"
python pipeline/02_gen_images_api.py episodes/ep02_ancient_winter --backend gemini

# 4. 一键配音、混音、总装、字幕烧录与自动质检
powershell -ExecutionPolicy Bypass -File .\pipeline\run_episode.ps1 episodes\ep02_ancient_winter -OutName final.mp4 -WithSubtitles
```
