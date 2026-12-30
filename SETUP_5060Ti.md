# 5060 Ti 工作站 · 一键拉取与全流程部署指南（v2）

> **目标机器**：RTX 5060 Ti 8GB / 32GB 内存 / Windows 10/11  
> **仓库地址**：`https://github.com/mumfordragg5-jpg/ai_video.git`  
> **核心变化（v2）**：现行流水线已彻底摆脱重型图生视频（不再强制安装 Wan2.2 / FramePack），**5 分钟即可完成克隆、看样片并跑通整套生产环境**。

---

## 第 1 步：确认基础软件（约 15 分钟）

| 软件 | 要求 | 说明 |
|---|---|---|
| Git | 最新版 | 用于拉取与推送仓库 |
| Python | 3.11 或 3.12（勾选 Add to PATH） | 跑配音、生图 API、混音、总装、质检 |
| Node.js | 20 / 22 LTS 及以上 | 跑 Playwright 叠层/连续动画渲染与 Three.js 3D 渲染 |
| FFmpeg | full build（gyan.dev，加入 PATH） | 音视频合成与抽帧质检 |
| Edge / Chrome | Windows 自带 Edge 即可 | 供 `playwright-core` 无头渲染使用 |
| 本地代理 | 端口 `7897` 或 `7890`（`setup_env.ps1` 自动探测） | 下载模型、调 Gemini/OpenAI API、上传 YouTube |
| Blender（可选） | 4.5 LTS（加入 PATH） | 制作复杂古代建筑/地宫 3D 剖面高潮片段时使用 |

---

## 第 2 步：克隆仓库 & 立即查看首条样片效果

```powershell
# 建议放到 D:\ai_video
cd D:\
git clone https://github.com/mumfordragg5-jpg/ai_video.git
cd D:\ai_video

# 直接双击/播放仓库内置的都江堰 95 秒成品样片与封面
start episodes\ep01_dujiangyan_pilot\out\final_pilot.mp4
start episodes\ep01_dujiangyan_pilot\out\cover_16x9.jpg
start episodes\ep01_dujiangyan_pilot\out\cover_3x4.jpg
```

---

## 第 3 步：一键安装全部依赖并重跑端到端验证

```powershell
# 一键安装 Python 包 + .tools Node 依赖 + 自动下载 Kokoro-82M 离线配音模型 (~115 MB)
powershell -ExecutionPolicy Bypass -File .\setup_env.ps1

# 端到端重跑都江堰样片验证（配音 -> 纯净混音 -> 30fps连续流场动画/叠层/封面 -> 合成 -> 自动QC）
powershell -ExecutionPolicy Bypass -File .\pipeline\run_episode.ps1 episodes\ep01_dujiangyan_pilot
```

> **提示**：
> - 在 5060 Ti 机器上如需 GPU 加速 Kokoro-ONNX，可将 `onnxruntime` 替换为 `onnxruntime-gpu`（CUDA 12.8+），15 分钟英文旁白可在 1 分钟内跑完。
> - 如需重新渲染 Three.js 3D 水流高潮片段：
>   ```powershell
>   powershell -ExecutionPolicy Bypass -File .\demos\dujiangyan_3d\render.ps1
>   ```

---

## 第 4 步：配置正式长片出图与 YouTube 自动发布（可选）

### A. 批量多图参考出图 API（推荐，15 分钟长片成本约 40–70 元）
```powershell
# 方案 1：Gemini Nano Banana API（推荐，多图参考角色+母场景一致性最佳）
$env:GEMINI_API_KEY = "<你的 Gemini API Key>"
python pipeline\02_gen_images_api.py episodes\ep02_ancient_winter --backend gemini

# 方案 2：OpenAI gpt-image-1
$env:OPENAI_API_KEY = "<你的 OpenAI API Key>"
python pipeline\02_gen_images_api.py episodes\ep02_ancient_winter --backend openai
```

### B. 本地 ComfyUI 零 API 费离线双模型方案（RTX 5060 Ti 8GB 已实测跑通）
采用全 Apache 2.0 商用友好双模型组合（共用 `qwen_3_4b_fp8_mixed.safetensors` 文本编码器，总计仅 `13.86 GB`，零 OOM）：
1. **Phase 1 空景母场景（纯文生图）**：`z_image_turbo_nvfp4.safetensors`（8 步，原生 Blackwell NVFP4）+ `ae.safetensors`；
2. **Phase 2 多图参考分镜（母图 + 主角卡）**：`flux-2-klein-4b-fp8.safetensors`（4 步，热态实测 `~10.6 秒/张` @ `1280×720`，180 镜长片仅需约 32 分钟）+ `flux2-vae.safetensors`；
3. 一键批量出图（自动分批减少模型切换，跑完自动调用 `/free` 释放显存以便衔接 CosyVoice3）：
   ```powershell
   .\.venv\Scripts\python.exe pipeline\02_gen_images_api.py episodes\ep02_ancient_winter --backend comfyui --auto-start-comfyui
   ```

### C. YouTube 自动发布（`social-auto-upload`）
按全局发布规范，通过代理 `http://127.0.0.1:7897` 使用 `--descf` 传入每期目录下的 `youtube_desc.txt` 及 `out/cover_16x9.jpg` 自动上传。

---

## 新机目录结构一览

```text
D:\ai_video\
├─ setup_env.ps1                # 一键环境初始化
├─ pipeline\                    # 全自动生产脚本（无任何盘符硬编码）
├─ assets_shared\               # 全频道共享主角设定图 + CC0 音效库
├─ demos\dujiangyan_3d\         # Three.js 纯代码 3D 工程演示
├─ episodes\<ep_id>\            # 每期独立工程（script_plan / masters / frames / out）
└─ docs\                        # 竞品验证报告 & 流水线 SOP 手册
```
