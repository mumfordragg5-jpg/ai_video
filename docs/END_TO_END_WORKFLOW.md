# Bronze & Jade · 端到端全自动长视频、1080p 上传母版与 Shorts 切片制作流程

> 本文档完整沉淀了 **EP01《都江堰》完整深度版（17:49 / 152 镜）** 从零调研到产出 **720p 纯净母版 + 1080p 原生矢量字幕上传母版 + 3 条 9:16 竖版引流 Shorts + 双规格封面 + 全套宣发包** 的真实工业化 SOP。所有命令均已在 **RTX 5060 Ti 8GB (Windows 11)** 工作站端到端实测跑通，可直接复用于后续所有期数。

---

## 一、全链路架构总览

```mermaid
flowchart TD
    A["阶段 1: 史料调研与分章编剧<br/>research_notes.md + chapters/ch01..07.json"] --> B["validate_plan.py --strict<br/>剧本/专名/镜号强校验"]
    B --> C["阶段 2A: 本地 ComfyUI 出母图<br/>Z-Image Turbo NVFP4 (6-8 张空景)"]
    C --> D["阶段 2B: 本地 ComfyUI 批量出分镜<br/>FLUX.2 Klein 4B FP8 + 单主角锚点"]
    D --> E["分章 Contact Sheet 审片<br/>--shots 定点重刷瑕疵镜"]
    E --> F["阶段 3: run_episode.ps1<br/>CosyVoice3 配音 + 混音 + 叠层/动效/3D + 720p 净版"]
    F --> G["阶段 4: 07_subtitles.py (方案 B)<br/>单次 Lanczos 1080p 上采样 + 原生 1920x1080 矢量 ASS"]
    F --> H["阶段 5: 08_render_shorts.py<br/>9:16 零裁切舞台 + Playwright 悬念顶栏/CTA + 竖版字幕"]
    G --> I["阶段 6: 参数核查 + 抽帧锐度复检<br/>walkthrough.md + youtube_desc.txt + Git 归档"]
    H --> I
```

---

## 二、硬件与环境前置规范（RTX 5060 Ti 8GB 工作站）

| 项目 | 标准路径 / 规范 | 说明 |
|---|---|---|
| **仓库目录** | `D:\work_file\ai_video\ai_video` | 所有脚本与输出均在 `D:` 盘，严禁往剩余空间紧张的 `C:` 盘写模型或缓存 |
| **Python 虚拟环境** | `.venv\Scripts\python.exe`（Python 3.11.9） | 复用 CUDA `torch 2.11.0+cu128` 与 `onnxruntime-gpu`；严禁使用系统 PATH 的 CPU 版 Python 3.14 |
| **本地 ComfyUI** | `D:\work_doc\Pixelle\comfyUI`（监听 `127.0.0.1:8188`） | 离线双模型：`z_image_turbo_nvfp4` + `flux-2-klein-4b-fp8` + 共享 `qwen_3_4b_fp8_mixed`（总计 13.86 GB，生图成本 \$0） |
| **本地 CosyVoice3** | `D:\work_doc\open_resource\CosyVoice` | 零样本真人声纹克隆，`Fun-CosyVoice3-0.5B`，自动重采样至 44.1 kHz |
| **网络代理分流铁律** | 本地服务直连 / 出海走 `127.0.0.1:7897` | ComfyUI (`:8188`) 必须 `trust_env=False` 绕过代理；国内平台发布必须 `--no-proxy-server`；YouTube (`sau`) / HF 走 `7897` |
| **Node 工具链** | `.tools\node_modules`（`playwright-core` / `three`） | 调用 `render_*.cjs` 时必须注入 `NODE_PATH=<repo>\.tools\node_modules` |

---

## 三、阶段 1：史料核查、分章编剧与剧本强校验

推荐配合全局 Skill `bronze-jade-scriptwriter` 执行：

1. **一手史料与工程数据核查**：汇总关键历史文献、现代实测工程数据与专名发音，写入 `episodes/<ep>/research_notes.md` 与 `outline.md`。
2. **分章模块化编写**：将 12–18 分钟长片拆分为 6–8 章（`chapters/ch01.json` ~ `ch07.json`），每镜严控 **12–20 英文词**、去 AI 演说腔，中式专名同步维护 `narration`（标准拼写，供字幕）与 `tts_text`（英文注音，供配音）。
3. **合并与严格校验**：
   ```powershell
   cd D:\work_file\ai_video\ai_video
   .\.venv\Scripts\python.exe episodes\<ep>\chapters\build_plan.py
   .\.venv\Scripts\python.exe pipeline\validate_plan.py episodes\<ep>\script_plan.json --strict
   ```
   > 必须通过 **0 Errors / 0 Warnings** 才允许进入出图阶段。

---

## 四、阶段 2：100% 本地离线双模型 Anchor-First 出图（成本 \$0）

### 4.1 启动本地 ComfyUI 服务
```powershell
Set-Location "D:\work_doc\Pixelle\comfyUI"
$env:HF_HOME = "D:\AI_Cache\.cache\huggingface"
$env:TEMP = "D:\AI_Cache\tmp"
$env:TMP  = "D:\AI_Cache\tmp"
& "D:\work_doc\Pixelle\comfyUI\venv\Scripts\python.exe" main.py --listen 127.0.0.1 --port 8188
```

### 4.2 Phase 1：生成并锁定 6–8 张空景母图（`masters[]`）
```powershell
cd D:\work_file\ai_video\ai_video
.\.venv\Scripts\python.exe pipeline\02_gen_images_api.py episodes\<ep> --backend comfyui --masters-only
```
- 模型自动选用 `Z-Image Turbo NVFP4`（8 步）；若母图带 `reference_images` 则自动切至 `FLUX.2 Klein 4B FP8`。
- 审阅自动生成的 `out/masters_contact_sheet.jpg`，对空间结构不够统一的母图可指定 `--masters m6,m8` 定向重刷，确认全套母图满分再跑分镜。

### 4.3 Phase 2：双图参考批量生成全片分镜（防分身铁律）
> **单主角防分身铁律**：向 `FLUX.2 Klein 4B` 传入主角参考图时，**严禁传三视图**（易引发双人/三头分身），必须使用裁切好的单姿态锚点 `assets_shared/character/protagonist_single.jpg`，并在 Prompt 中声明 `ONLY ONE single character`。

```powershell
.\.venv\Scripts\python.exe pipeline\02_gen_images_api.py episodes\<ep> --backend comfyui --shots-only
```
- 实测 RTX 5060 Ti 8GB 批量跑 136 张分镜总耗时 **28 分 20 秒**（均速 **12.5 秒/张**，0 OOM），结束时自动调用 `POST /free` 释放显存。

### 4.4 分章 Contact Sheet 审片与定点精修
- 按章节拼出预览图（`out/review_ch01.jpg` ~ `ch07.jpg`）逐镜人工核查；
- 对存在轻微构图/多人物/多余文字的镜头重写 Prompt 后定点复刷：
  ```powershell
  .\.venv\Scripts\python.exe pipeline\02_gen_images_api.py episodes\<ep> --backend comfyui --shots s015,s029,s036 --force
  ```

---

## 五、阶段 3：CosyVoice3 配音、混音与 720p 母版总装

一条总控命令串起 **配音对齐 → 混音 → 叠层/30fps 动效/3D 片段/双封面 → 720p 无字幕母版 → 720p 字幕版 → 双质检**：

```powershell
cd D:\work_file\ai_video\ai_video
$env:PATH = "$PWD\.venv\Scripts;D:\ffmpeg\ffmpeg-8.1.1-full_build-shared\bin;$env:PATH"
$cosy = "D:\work_doc\open_resource\CosyVoice"

powershell -ExecutionPolicy Bypass -File .\pipeline\run_episode.ps1 `
  episodes\ep01_dujiangyan_full `
  -TTSBackend cosyvoice `
  -CosyVoiceRoot $cosy `
  -CosyVoiceModelDir "$cosy\pretrained_models\Fun-CosyVoice3-0.5B" `
  -CosyVoicePromptWav "$cosy\voice-my-women-English.mp3" `
  -OutName final_dujiangyan_full.mp4 `
  -WithSubtitles
```

### 本阶段核心产出
| 文件 | 说明 |
|---|---|
| `storyboard_cosyvoice.json` | CosyVoice3 真实语音时间轴快照（后续 1080p 字幕重烧、Shorts 切片、YouTube 时间戳均以此为唯一真相源） |
| `out/final_dujiangyan_full.mp4` | **720p 无字幕纯净母版**（`1280×720 @ 30fps`, `75.41 MB`, `sync_diff=0.006s`） |
| `out/final_dujiangyan_full_subtitled.mp4` | 720p 预览字幕版（`81.81 MB`，含 `Default / AboveFooter / AboveStats` 三档避让） |
| `out/final_dujiangyan_full.srt` | 独立外挂英文字幕（223 块，单行 ≤ 48 字符，双行上限） |
| `out/cover_16x9.jpg` & `out/cover_3x4.jpg` | 16:9 YouTube 高清封面 + 3:4 黄金安全区竖版封面 |

---

## 六、阶段 4：生成 1080p 上传母版（方案 B：单次上采样 + 原生矢量字幕）

### 为什么选方案 B（而不直接放大 720p 字幕版或跑固定 10 Mbps）？
1. **输入必须是无字幕纯净版**：如果直接把 720p 已烧录字幕的视频放大到 1080p，字幕边缘会产生 1.5× Lanczos 模糊与振铃；方案 B 在单条 FFmpeg 滤镜链中先将无字幕画面 `lanczos` 放大至 `1920×1080`，再用 `libass` 在 **1080p 原生画布上实时矢量渲染字幕**，1:1 像素对比下字幕笔画极其锐利。
2. **仅此一次编码 + 音频无损直拷**：视频只经过 1 次 `libx264` 编码，音频采用 `-c:a copy`（AAC 44.1 kHz 2ch 192 kbps 逐字节无损拷贝）。
3. **CRF 18 + `preset slow` 优于固定 10 Mbps**：对 2D 扁平手绘长片，固定 10 Mbps 会产生 ~1.35 GB 冗余体积；实测 `CRF 18 / slow / High Profile` 仅 **128.83 MB**（视频均码率 `0.81 Mbps`、总均码率 `1.01 Mbps`），视觉无损且上传 YouTube 即可触发 1080p 高阶转码档位。

### ASS 1080p 1.5× 等比缩放校验标准
`pipeline/07_subtitles.py` 根据 `scale = target_height / 720.0 = 1.5` 自动生成 `build_segs/<stem>_subtitles_1920x1080.ass`：

| 参数 | 720p 基准值 | 1080p 实测值（×1.5） | 用途 |
|---|:---:|:---:|---|
| `PlayResX × PlayResY` | `1280 × 720` | **`1920 × 1080`** | 原生 1080p 矢量渲染坐标系 |
| `Fontsize` / `Outline` / `Spacing` | `29` / `8` / `0.4` | **`44` / `12` / `0.6`** | 字号、底框内边距与字距完全等比 |
| `MarginL` / `MarginR` | `72` | **`108`** | 左右安全边距 |
| `Default` (`MarginV`) | `18` | **`27`** | 常规画面底部安全区 |
| `AboveFooter` (`MarginV`) | `78` | **`117`** | 避让终章 `BRONZE & JADE` 底栏 |
| `AboveStats` (`MarginV`) | `146` | **`219`** | 避让 `scene_stats` 三栏双行青铜数据卡片（如 `s115`） |

### 一键执行命令
```powershell
cd D:\work_file\ai_video\ai_video
.\.venv\Scripts\python.exe pipeline\07_subtitles.py `
  episodes\ep01_dujiangyan_full `
  --video-name final_dujiangyan_full.mp4 `
  --storyboard storyboard_cosyvoice.json `
  --out-video final_dujiangyan_full_subtitled_1080p_upload.mp4 `
  --target-width 1920 `
  --target-height 1080 `
  --profile high `
  --crf 18 `
  --preset slow
```

### 必检项（完成后执行）
- 用 `ffprobe` 核实：`1920×1080 @ 30fps`、`h264 (High)`、`aac 44100Hz 2ch 192kbps`、`sync_diff <= 0.02s`；
- 抽查至少 3 帧分别覆盖 `Default`、`AboveStats`（重点检查含双行卡片的镜头如 `s115` 及其 1:1 像素局部裁剪）和 `AboveFooter`，确认字边锐利且零遮挡。

---

## 七、阶段 5：9:16 竖版引流 Shorts 批量切片

每期长片精选 3 个最抓人的 48–58 秒高能段落，用 `pipeline/08_render_shorts.py` + `pipeline/render_shorts_overlay.cjs` 一键切片为 YouTube Shorts / TikTok 竖版视频：

### 视觉架构（`1080×1920 @ 30fps`）
- **背景层**：同源视频放大裁切 + 高斯虚化（`gblur=sigma=28`）+ 降亮度，呈现随场景变换的同色氛围底幕；
- **中景舞台（`y=560..1168`, `1080×608`）**：**100% 保留完整 16:9 画面零裁切**，绝不截断单主角与底部三栏数据卡片；
- **品牌叠加层（Playwright RGBA PNG）**：顶部双色悬念标题 + 细金框边 + 底部 `▶ FULL 18-MIN BREAKDOWN ON BRONZE & JADE` 引流 CTA，FFmpeg 侧必须以 `-loop 1 -framerate 30 -i overlay.png` + `overlay=0:0:shortest=1` 全程锁帧；
- **竖版大字幕 + 防爆音**：基于 `storyboard_cosyvoice.json` 重映射时间轴，字幕居中锚定于舞台正下方安全区（`y=1222`，单行 ≤ 34 字符），同时在非连续跳镜点自动添加 `0.05s` 音频微淡入淡出消除拼接爆音。

### 一键执行命令
```powershell
cd D:\work_file\ai_video\ai_video
.\.venv\Scripts\python.exe pipeline\08_render_shorts.py `
  --episode episodes\ep01_dujiangyan_full `
  --config episodes\ep01_dujiangyan_full\shorts_plan.json
```

### 必检项
- 检查控制台 `shorts_manifest.json` 全部 `QC=PASS`（`1080×1920`、时长 `< 60s`、`sync_diff <= 0.05s`）；
- 逐条肉眼核查 `out/shorts/qc_<slug>_strip.jpg` 4 帧抽检条，确认顶栏标题、底栏 CTA 与居中字幕全程可见且零碰撞。

---

## 八、阶段 6：时间戳校准、交付归档与 Git 提交规范

1. **校准 YouTube 章节时间戳**：根据 `storyboard_cosyvoice.json` 中各章首镜的真实 `start_sec` 更新 `youtube_desc.txt`（格式 `MM:SS - Chapter Title`，YouTube 自动渲染章节进度条）。
2. **双份交付报告与总表登记**：将含技术指标、`carousel` 抽帧图集、规范亮点与全套海内外宣发包的 `walkthrough.md` 同时保存至 `episodes/<ep>/walkthrough.md` 与智能体工件区，并在仓库根目录 `DELIVERY_REPORTS_INDEX.md` 追加一行记录。
3. **Git 提交边界与 GitHub 100 MB 单文件红线**：
   - GitHub 对普通仓库有 **100.00 MB 单文件硬限制**；
   - 以下**可 100% 复现的中间产物 / 超大上传母版**必须留在 `.gitignore` 中，不入库：
     - `episodes/*/build_segs/`、`episodes/*/rendered_plates/`、`episodes/*/audio/`
     - `episodes/*/out/*_1080p_upload.mp4`、`episodes/*/out/*_1440p_upload.mp4`（如 128.83 MB 上传母版，本地执行阶段 4 命令 2 分多钟即可复现）
     - `episodes/*/out/shorts/_overlays/`、`episodes/*/out/shorts/*.ass`
   - 以下资产入库版本控制：全套 `pipeline/` 脚本、文档、`script_plan.json`、`chapters/`、`storyboard_cosyvoice.json`、`shorts_plan.json`、`youtube_desc.txt`、`shorts_hooks.md`、`walkthrough.md`、`DELIVERY_REPORTS_INDEX.md`、双封面、720p 母版（<100 MB）及 3 条轻量 Shorts 成片（每条 4–5 MB）与宣发包。

---

## 九、实测基准账本（以 `ep01_dujiangyan_full` 17:49 长片为例）

| 工序 | 工具 / 模型 | 实测耗时 | 成本 / 体积产出 |
|---|---|---:|---|
| 调研 + 7 章 152 镜剧本 + 校验 | `bronze-jade-scriptwriter` + `validate_plan.py` | ~10 min | 2,210 词，0 Errors / 0 Warnings |
| 8 张空景母图 + 2 张定向重刷 | ComfyUI `Z-Image Turbo NVFP4` / `FLUX.2` | ~2 min | \$0 |
| 136 张分镜 + 9 张定点精修 | ComfyUI `FLUX.2 Klein 4B FP8` | ~30 min | \$0（均速 12.5s/张，0 OOM） |
| CosyVoice3 配音 + 混音 + 720p 总装 + QC | `run_episode.ps1` | 27 min 13 s | 净版 `75.41 MB` / 字幕版 `81.81 MB` |
| 1080p 上传母版（方案 B 单次编码） | `07_subtitles.py` (`CRF 18 / slow / High`) | 2 min 45 s | `128.83 MB`（`0.81 Mbps` 视频均码率） |
| 3 条 9:16 引流 Shorts + QC 条 | `08_render_shorts.py` | 1 min 20 s | `5.44 + 4.46 + 4.31 MB`（3/3 PASS） |
| **总计（单期 ~18 分钟长片 + 3 条 Shorts）** | **100% 本地 RTX 5060 Ti 离线完成** | **~73 min** | **API 费用 \$0** |
