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

> 详细 5060 Ti 工作站配置见 [SETUP_5060Ti.md](SETUP_5060Ti.md)，完整项目规划见 [PLAN.md](PLAN.md)，分镜与生图 SOP 见 [docs/PIPELINE_GUIDE.md](docs/PIPELINE_GUIDE.md)。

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
│  ├─ character/protagonist_ref.jpg # 频道通用原创 IP：竹斗笠极简火柴人三视图设定卡
│  └─ sfx_library/                  # 真实录制的 CC0 Foley 音效库目录与规范
├─ pipeline/                        # 可复用全自动生产流水线（零硬编码路径）
│  ├─ new_episode.py                # 一键创建新期目录与 script_plan.json 模板
│  ├─ 01_tts_align.py               # Audio-First 离线 Kokoro-82M 配音 + 专名注音 + 自动生成时间轴
│  ├─ 02_gen_images_api.py          # 多图参考批量生图器（支持 Gemini Nano Banana / OpenAI / Contact Sheet）
│  ├─ 04_mix_audio.py               # 播客级纯净人声 + 低频青铜氛围 + 章节音乐/实录 SFX 混音
│  ├─ 05_assemble_video.py          # 总装引擎（静帧 + 连续 2D 动画 + 3D 视频段 + 双封面）
│  ├─ 06_qc_check.py                # 自动化质检（音画同步、第 1 帧防黑屏检测、12 格抽帧拼图）
│  ├─ render_overlays.cjs           # 零错字标题卡 / 左上角地标徽章 / 实景底部指标条 / 双封面渲染器
│  ├─ render_yuzui_anim.cjs         # 30fps 连续手绘鱼嘴动态分水演示（概览 -> 枯水 -> 洪水排沙）
│  ├─ prepare_composites.py         # 白底角色高精度抠图合成与电影景别裁切工具
│  └─ run_episode.ps1               # 单期一键全流程总控脚本
├─ demos/
│  └─ dujiangyan_3d/                # Three.js 纯代码 3D 都江堰流体演示（10s 样片 + 完整源码）
├─ episodes/
│  └─ ep01_dujiangyan_pilot/        # 首条跑通样片（母图、分镜、脚本、封面、成片、YouTube 文案）
└─ docs/
   ├─ competition_report.md         # YouTube 英文中国历史赛道 32 频道竞品验证报告
   └─ PIPELINE_GUIDE.md             # 工业化制作 SOP（剧本 Schema、生图一致法、音频与连贯性避坑）
```

---

## 四、新建下一期（例如 15 分钟正式长片）

```powershell
# 1. 创建新期骨架
python pipeline/new_episode.py ep02_ancient_winter --title "How People Survived Winter in Ancient China" --year "1100 AD" --subtitle "NO COAL • NO GLASS"

# 2. 在 episodes/ep02_ancient_winter/masters/ 放入 6-8 张母场景图，完善 script_plan.json
# 3. （可选）调用 API 批量多图参考生成分镜并出联系表人工抽检
$env:GEMINI_API_KEY = "<YOUR_KEY>"
python pipeline/02_gen_images_api.py episodes/ep02_ancient_winter --backend gemini

# 4. 一键配音、混音、总装与自动质检
powershell -ExecutionPolicy Bypass -File .\pipeline\run_episode.ps1 episodes\ep02_ancient_winter --OutName final.mp4
```
