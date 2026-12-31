# Bronze & Jade · 端到端全自动长视频、1080p 上传母版与 Shorts 切片制作流程

> 本文档是 **Bronze & Jade** 频道从零调研到产出 **1080p 上传母版 + 3 条 9:16 竖版引流 Shorts + 双封面 + 全套宣发包** 的标准操作手册（SOP）。  
> **质量红线与自动化门禁标准**见 [PRODUCTION_STANDARDS.md](PRODUCTION_STANDARDS.md)（所有命令均已与当前 `pipeline/*.py` 实际参数 100% 逐字对齐）。

---

## 一、全链路架构总览

```mermaid
flowchart TD
    A["阶段 1: 史料调研与分章编剧<br/>research_notes.md + chapters/ch01..07.json"] --> B["validate_plan.py --strict<br/>剧本/节奏/专名/反夸大史实校验"]
    B --> C["阶段 2A: 本地 ComfyUI 出母图<br/>--phase masters (Z-Image Turbo NVFP4)"]
    C --> D["阶段 2B: 本地 ComfyUI 批量出分镜<br/>--phase shots (FLUX.2 Klein 4B + 单主角锚点)"]
    D --> E["分章 Contact Sheet 审片<br/>--shots s01,s08 --overwrite 定点重刷"]
    E --> F["阶段 3: run_episode.ps1<br/>增量 CosyVoice3(1.08x) + -14 LUFS 混音 + Ken Burns 运镜 + 1080p 总装 + QC"]
    F --> G["阶段 4: 字幕双轨交付<br/>YouTube 优先无字幕 1080p+SRT / 需要硬字幕走 07_subtitles.py + --ass 碰撞校验"]
    F --> H["阶段 5: 08_render_shorts.py<br/>9:16 舞台(16:9或4:3) + 可选3秒钩子 + 连续氛围音 + -14 LUFS"]
    G --> I["阶段 6: 时间戳校准 + 诚信质检报告<br/>walkthrough.md + youtube_desc.txt + Git 归档"]
    H --> I
```

---

## 二、硬件与环境前置规范（RTX 5060 Ti 8GB 工作站）

| 项目 | 标准路径 / 规范 | 说明 |
|---|---|---|
| **仓库目录** | `D:\work_file\ai_video\ai_video` | 所有脚本与输出均在 `D:` 盘，严禁往剩余空间紧张的 `C:` 盘写模型或缓存 |
| **Python 虚拟环境** | `.venv\Scripts\python.exe`（Python 3.11.9） | 复用 CUDA `torch 2.11.0+cu128` 与 `onnxruntime-gpu`；严禁使用系统 PATH 的 CPU 版 Python 3.14 |
| **本地 ComfyUI** | `D:\work_doc\Pixelle\comfyUI`（监听 `127.0.0.1:8188`） | 离线双模型：`z_image_turbo_nvfp4` + `flux-2-klein-4b-fp8` + 共享 `qwen_3_4b_fp8_mixed`（总计 13.86 GB，生图成本 \$0） |
| **本地 CosyVoice3** | `D:\work_doc\open_resource\CosyVoice` | 零样本真人声纹克隆，`Fun-CosyVoice3-0.5B`，默认语速 `1.08×`，支持逐镜哈希增量缓存 |
| **网络代理分流铁律** | 本地服务直连 / 出海走 `127.0.0.1:7897` | ComfyUI (`:8188`) 自动 `trust_env=False` 绕过代理；国内平台发布必须 `--no-proxy-server`；YouTube (`sau`) / HF 走 `7897` |
| **Node 工具链** | `.tools\node_modules`（`playwright-core` / `three`） | 调用 `render_*.cjs` 时必须注入 `NODE_PATH=<repo>\.tools\node_modules` |

---

## 三、阶段 1：建骨架、史料核查、分章编剧与强校验

推荐配合全局 Skill `bronze-jade-scriptwriter` 执行：

1. **创建新期骨架（默认原生 `1920×1080`、`cosyvoice_speed=1.08`）**：
   ```powershell
   cd D:\work_file\ai_video\ai_video
   .\.venv\Scripts\python.exe pipeline\new_episode.py <ep_id> --title "<TITLE>" --year "<YEAR>" --subtitle "<SUBTITLE>"
   ```
2. **一手史料核查与反例验证**：将核验数据与出处写入 `episodes/<ep>/research_notes.md` 与 `outline.md`，**严禁无出处绝对化表述**（如 `never stopped`、`0 min downtime`、`world's oldest` 未加限定语、`every ancient canal died`）。
3. **分章扩写 + 合并 + 严格校验**：
   - 拆分为 `chapters/ch01.json` ~ `ch0N.json`，单镜严控 **10–20 英文词**（硬顶 26 词）、均镜 **4.0–5.5 秒**；中式专名同步维护 `narration` 与 `tts_text`。
   - 合并后必须通过校验器（自动检查绝对化史实夸大、单镜词数、均镜节奏、重复图、1080p 画布与单主角约束）：
     ```powershell
     .\.venv\Scripts\python.exe episodes\<ep>\chapters\build_plan.py
     .\.venv\Scripts\python.exe pipeline\validate_plan.py episodes\<ep>\script_plan.json --strict
     ```

---

## 四、阶段 2：100% 本地离线双模型 Anchor-First 出图（成本 \$0）

### 4.1 启动本地 ComfyUI 服务（或直接使用 `--auto-start-comfyui`）
```powershell
Set-Location "D:\work_doc\Pixelle\comfyUI"
$env:HF_HOME = "D:\AI_Cache\.cache\huggingface"
$env:TEMP = "D:\AI_Cache\tmp"
$env:TMP  = "D:\AI_Cache\tmp"
& "D:\work_doc\Pixelle\comfyUI\venv\Scripts\python.exe" main.py --listen 127.0.0.1 --port 8188
```

### 4.2 Phase 1：生成并锁定 6–8 张空景母图（`--phase masters`）
```powershell
cd D:\work_file\ai_video\ai_video
.\.venv\Scripts\python.exe pipeline\02_gen_images_api.py episodes\<ep> --backend comfyui --phase masters
```
- 审阅 `out/masters_contact_sheet.jpg`，若个别母图需要定向重刷，使用 `--shots <master_id> --overwrite`：
  ```powershell
  .\.venv\Scripts\python.exe pipeline\02_gen_images_api.py episodes\<ep> --backend comfyui --phase masters --shots m6_winter_dredge,m8_modern_dujiangyan --overwrite
  ```

### 4.3 Phase 2：双图参考批量生成分镜（`--phase shots`）
> **单主角防分身铁律**：主角参考图统一使用单姿态裁切图 `assets_shared/character/protagonist_single.jpg`（绝不传三视图），单主角 Prompt 必须声明 `ONLY ONE single ... character`。

```powershell
.\.venv\Scripts\python.exe pipeline\02_gen_images_api.py episodes\<ep> --backend comfyui --phase shots
```
- 跑完自动调用 `POST /free` 释放显存。

### 4.4 人工审片与定点精修（`--shots ... --overwrite`）
- 审阅全部分章 Contact Sheet 后，对问题镜头重写 Prompt 并定向重刷：
  ```powershell
  .\.venv\Scripts\python.exe pipeline\02_gen_images_api.py episodes\<ep> --backend comfyui --phase shots --shots s015_summer_drown,s029_survey_valley --overwrite
  ```

---

## 五、阶段 3：增量 CosyVoice3 配音、-14 LUFS 混音、运镜总装与自动 QC

一条总控命令串起 **增量配音对齐 → Plan A 纯净广播级人声 EQ/轻压缩 + 极轻章节钟声 + 两遍式 `-14 LUFS`（零持续嗡鸣） → 原生 1080p Playwright 叠层 + 交替 Ken Burns 运镜 + 章节淡入 + 30fps 动效/3D/双封面 → 字幕 → 严格 QC（含响度门禁与 ASS 坐标防遮挡校验）**：

```powershell
cd D:\work_file\ai_video\ai_video
$env:PATH = "$PWD\.venv\Scripts;D:\ffmpeg\ffmpeg-8.1.1-full_build-shared\bin;$env:PATH"
$cosy = "D:\work_doc\open_resource\CosyVoice"

powershell -ExecutionPolicy Bypass -File .\pipeline\run_episode.ps1 `
  episodes\<ep> `
  -TTSBackend cosyvoice `
  -CosyVoiceRoot $cosy `
  -CosyVoiceModelDir "$cosy\pretrained_models\Fun-CosyVoice3-0.5B" `
  -CosyVoicePromptWav "$cosy\voice-my-women-English.mp3" `
  -OutName final_<ep>.mp4 `
  -Motion kenburns `
  -WithSubtitles
```

### 常用迭代开关
- **仅改了 2–3 镜台词**：直接重跑（不加 `-SkipTTS` 也不加 `-ForceTTS`），`01_tts_align.py` 自动命中 `audio/lines/tts_cache.json`，**只重配改过的那几镜**（几十秒完成），并自动重算时间轴！
- **全部强制重配**（如换音色文件）：附加 `-ForceTTS`。
- **仅改了画面/叠层/混音**：附加 `-SkipTTS` 跳过配音。
- **极速冒烟测试**（临时关闭运镜加速）：附加 `-Motion static`。

---

## 六、阶段 4：YouTube 字幕双轨策略 & 旧 720p 工程升级 1080p 上传母版

### 6.1 新期数（原生 `1920×1080`）的推荐交付方式
- **YouTube 出海长片（推荐）**：上传**无字幕原生 1080p 母版** `out/final_<ep>.mp4` + 外挂标准英文 `out/final_<ep>.srt`（可额外提供西/葡/印多语种 `.srt`），让观众自由开关字幕并支持平台自动翻译；
- **需要常驻硬字幕 / 国内搬运**：使用 `-WithSubtitles` 产出的 `out/final_<ep>_subtitled.mp4`，并通过 `06_qc_check.py --ass` 完成数学坐标碰撞校验。

### 6.2 历史 720p 旧工程升级 1080p 上传母版（方案 B）
对于早期 720p 工程（如 `ep01_dujiangyan_full`），严禁直接把 720p 硬字幕版放大；应基于**无字幕纯净版**单次 `lanczos` 上采样 + 在 `1920×1080` 画布原生矢量烧录字幕（`CRF 18 / preset slow / High Profile`，音频 `-c:a copy`）：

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

---

## 七、阶段 5：9:16 竖版引流 Shorts 批量切片

编写 `episodes/<ep>/shorts_plan.json`（每条严控 **48–58 秒**）：
- 推荐为每条 Short 准备独立 2–3 秒钩子语音 `hook_wav` + `hook_text`，避免从正片中段无上下文切入；
- 含三栏宽数据卡的段落设 `"stage_aspect": "16:9"`（保留全宽零裁切），纯动作高燃段落可设 `"stage_aspect": "4:3"`（`1080×810` 更大竖屏画面占比）；
- 默认启用 Plan A 纯净广播级人声母带（基于纯人声轨 `audio/narration_full.wav` 切片平滑淡入淡出、`pad_level = 0.0` 零低频嗡鸣）+ 两遍式 `-14 LUFS` 响度标准化。

```powershell
cd D:\work_file\ai_video\ai_video
.\.venv\Scripts\python.exe pipeline\08_render_shorts.py `
  --episode episodes\<ep> `
  --config episodes\<ep>\shorts_plan.json
```

### 自动化 QC 与人工复检标准
- `shorts_manifest.json` 必须全部 `qc_pass: true`（`1080×1920`、`duration <= 60.0s`、`sync_diff <= 0.10s`、`-16.5 <= I <= -12.5 LUFS`）；
- 肉眼逐条复查 `out/shorts/qc_<slug>_strip.jpg` 4 帧质检条，确认顶栏、底栏 CTA 与居中字幕全程持久锁帧、无遮挡。

---

## 八、阶段 6：时间戳校准、发布隔离与 Git 仓库规范

1. **精确校准时间戳**：严格按 `storyboard_cosyvoice.json` 中各章首镜 `start_sec` 更新 `youtube_desc.txt`。
2. **YouTube 账号隔离规范**：
   - **Bronze & Jade** 使用专属独立英文历史频道 **`@BronzeAndJade`**（`sau` 账号别名：**`BronzeAndJade`**），**严禁误用科技频道账号 `FrontierTechExplainer`**！
   - 完成 `sau youtube login --account BronzeAndJade` 后，按以下模板排期上传（出海需开本地代理 `127.0.0.1:7897`）：
     ```powershell
     cd D:\work_doc\CapCutDemo\YouTubeVideo\social-auto-upload
     sau youtube upload-video `
       --account BronzeAndJade `
       --file "D:\work_file\ai_video\ai_video\episodes\<ep>\out\final_<ep>.mp4" `
       --thumbnail "D:\work_file\ai_video\ai_video\episodes\<ep>\out\cover_16x9.jpg" `
       --title "<TITLE_UNDER_100_CHARS>" `
       --descf "D:\work_file\ai_video\ai_video\episodes\<ep>\youtube_desc.txt" `
       --tags "<TAG1,TAG2,TAG3>" `
       --visibility public
     ```
3. **双份交付报告与总表登记**：如实填写工具实测值（LUFS、ASS 坐标校验结果、抽帧数量），保存于 `episodes/<ep>/walkthrough.md` 并登记 `DELIVERY_REPORTS_INDEX.md`。
4. **Git 仓库大文件治理**：
   - GitHub 单文件超过 50 MB 告警、超过 100 MB 直接拒绝推送；
   - `.gitignore` 已永久排除 `build_segs/`、`rendered_plates/`、`audio/`、`*_1080p_upload.mp4`、`*_1440p_upload.mp4`、`out/shorts/_overlays/`、`out/shorts/*.ass`；
   - 后续新期数的完整长片 MP4 建议改用 **Git LFS** 或网盘/GitHub Release 归档，仓库正文只存代码、剧本 JSON、时间轴快照、双封面、宣发文档与轻量质检图。
