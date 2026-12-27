# Bronze & Jade · YouTube 出海自动化视频规划（v2 实战升级版）

> **硬件**：主控笔记本 + GPU 工作站（RTX 5060 Ti 8GB / 32GB 内存）  
> **频道定位**：英文无出镜硬核长视频频道（**古代历史 · 古代生存 · 古代工程黑科技**）  
> **首条验证片**：[ep01_dujiangyan_pilot/out/final_pilot.mp4](episodes/ep01_dujiangyan_pilot/out/final_pilot.mp4)（已全链路跑通并通过质检）

---

## 0. 核心架构转向：为什么砍掉“写实 AI 视频拼接”，升级为“Shelter Log 风格化混合流”？

结合 [competition_report.md](docs/competition_report.md) 的竞品验证与对百万爆款频道 *The Shelter Log*（13 条视频 390 万播放，单条《How People Survived Winter Before Electricity》286 万播放）的逐帧逆向拆解，我们做出了决定性的技术路线升级：

| 维度 | v1 旧规划（写实 AI 图生视频流） | **v2 现行路线（已通过都江堰样片验证）** |
|---|---|---|
| **主力画面** | 30% Wan2.2 / FramePack 视频 + 40% 写实 AI 图 | **65% 固定角色 + 母场景强一致 2D 手绘静帧 + 25% 连续动态原理图/实景叠标 + 10% 真 3D 工程高潮** |
| **观众观感** | 英文观众对写实 AI 塑料感/错甲/变形脸日益反感 | 极简“竹斗笠火柴人”+ 干净墨线绘本风，**零恐怖谷、高辨识度、天然免疫 AI 审美疲劳** |
| **算力与耗时** | 5060 Ti 8GB 挂整夜跑 I2V，抽卡返工率极高 | **0% 重型 I2V**；全靠多图参考出图 + 代码渲染 2D/3D 动画，单期半天可成片 |
| **YouTube YPP 过审** | 写实拼接容易被误判“非原创内容 (Inauthentic Content)” | **极高**：原创 IP 角色 + 逐句定制分镜 + 真实工程原理演示 + 史料信源核查 |
| **自动化可控性** | 视频生成随机性大 | **极高**：一切由 `script_plan.json` → `storyboard.json` 唯一真相源驱动 |

> [!WARNING]
> **YouTube 变现政策红线（2025.07 新规）**：严禁批量模板拼接或搬运；每期必须保证**原创有信源的叙事脚本 + 定制分镜与原创工程图解 + 清晰剪辑设计**。上传时如实勾选 AI 辅助内容声明（如适用），不做儿童向内容。

---

## 1. 内容策略：用“生存与工程视角”打通三大支柱

将宏大历史降维为 **“具体的人、具体的时间线、具体的物理/生存抉择”**（*The Shelter Log* 已被验证的 286 万播放引擎）：

| 内容支柱 | 核心叙事模板 | 英文爆款选题储备（通用钩子 + 中国硬核内核） |
|---|---|---|
| **① 古代工程与黑科技**（主力高 RPM） | 致命工程难题 → 反常识设计 → 2D 连续流体图 + 3D 剖面演示 → 千年延续 | • *The 2,200-Year-Old Machine That Still Feeds 10 Million People — Without a Dam*（都江堰，已完成样片）<br>• *How Ancient China Moved Grain 1,100 Miles Uphill Without Engines*（大运河复式船闸）<br>• *The 1,400-Year-Old Stone Bridge That Survived 10 Major Earthquakes*（赵州桥敞肩拱） |
| **② 古代极端生存**（最易出大爆款） | 按月/按天跟拍普通家庭或边塞士卒的生存清单与致命误区 | • *How People Survived Winter in Ancient China (No Coal, No Glass)*<br>• *How a Han Dynasty Soldier Survived 365 Days on the Great Wall* |
| **③ 帝王与王朝机制**（大流量基本盘） | 保留“每一个 X 是怎么……”或制度崩塌链路，用固定角色演活细节 | • *How Every Emperor of the Qin Dynasty Died*<br>• *Why the Bronze Age Collapse Never Reached China* |

---

## 2. 生产流水线架构（已全部代码化落地 `pipeline/`）

```mermaid
flowchart LR
  S1["1. 史料调研 & 编写<br/>script_plan.json"] --> S2["2. Audio-First 离线配音<br/>Kokoro-82M (01_tts_align.py)"]
  S2 --> S3["3. 锁母场景 & 多图参考出图<br/>Gemini/OpenAI API (02_gen_images_api.py)"]
  S2 --> S4["4. 纯净录音棚混音<br/>(04_mix_audio.py)"]
  S3 --> S5["5. 总装渲染: 叠层/30fps连续原理动画/<br/>3D片段/双封面 (05_assemble_video.py)"]
  S4 --> S5
  S5 --> S6["6. 自动抽帧质检<br/>(06_qc_check.py)"]
  S6 --> S7["7. YouTube 上传<br/>(sau + --descf + 16:9封面)"]
```

### 在都江堰样片中沉淀下来的 5 条黄金工程铁律
1. **Audio-First（先配音、再定帧）**：用离线 `Kokoro-82M`（`am_michael @ 1.12x`）先合成每句精确 WAV，自动反推 `storyboard.json` 毫秒级起止点，彻底告别音画不同步。
2. **中式专名 `tts_text` 发音层**：画面字幕与文案保留标准拼写（`Li Bing / Sichuan / Yuzui / Baopingkou`），在 `tts_text` 中配置英文注音拼写（`Lee Bing / Sichwan / Yoo-zway / Bow-ping-koh`），零错音。
3. **跨镜强一致性的正确打开方式**：每期只先精绘 **6–8 张空景母场景图（`masters/`）** + 复用全频道统一的 **竹斗笠主角卡（`assets_shared/character/protagonist_ref.jpg`）**，再用多图参考编辑模型生成全部天气/昼夜/动作镜头。
4. **视觉连贯性铁律（严禁生硬 PPT 切页）**：数据展示绝不硬切灰/黑底纯文字卡片！原理数据做成**同一张手绘底图上的 30fps 连续动态流场演示**（如 `render_yuzui_anim.cjs`），关键规格做成**实景推近 + 底部半透明青铜金指标条**（`scene_stats`）。
5. **声音纯净度铁律（严禁白噪声硬凑环境音）**：数学白噪声滤波的“风雨/水流声”极易听成刺耳电流杂音。默认保持 **纯净播客级人声 + 6% 极轻青铜暖和声 + 章节编钟/古筝点缀**；若需环境/Foley 音效，仅使用放入 `assets_shared/sfx_library/` 的**真实录制 CC0 WAV**。

---

## 3. 单期 15 分钟长视频（~200 镜）成本与耗时账本

| 环节 | 工具方案 | 单期 15 分钟耗时 | 硬成本 |
|---|---|---:|---:|
| **脚本 & 分镜设计** | Antigravity + 权威史料/论文核查 | 30 分钟 | 0 元 |
| **母图 + ~180 张分镜出图** | `02_gen_images_api.py`（Gemini Nano Banana API 或 GPT-Image-1 API） | 20–30 分钟（并发） | **约 35–70 元**（\$5–\$10） |
| **英文纪录片旁白** | 本地离线 `Kokoro-82M ONNX`（5060 Ti 跑 15 分钟仅需 < 1 分钟） | 1–5 分钟 | **0 元** |
| **连续 2D 原理动画 + 3D 片段** | Playwright 2D Canvas + Three.js / Blender 4.5 EEVEE Next | 15 分钟 | **0 元** |
| **总装压制 + 双封面 + 自动质检** | `run_episode.ps1`（Playwright + FFmpeg） | 3–5 分钟 | **0 元** |

---

## 4. 阶段推进计划

| 阶段 | 目标 | 当前状态 |
|---|---|---|
| **P0 样片验证与工程化** | 跑通《都江堰》样片、确立主角 IP 与视觉连续性标准、代码与文档上 GitHub | ✅ **已完成**（`ep01_dujiangyan_pilot`） |
| **P1 正式长片 EP01** | 将《都江堰》扩写为 **12–15 分钟正式完整版**（约 180 镜，平均 4 秒/镜）+ 切 3 条 Shorts + 注册 `@BronzeAndJade` 频道发布 | ⏳ 下一步（在 5060 Ti 新机展开） |
| **P2 稳定双更** | 每周 1–2 期长视频（交替上线古代工程与古代生存）+ 3–5 条 Shorts，追踪 CTR 与 30 秒留存迭代 | ⏳ 待启动 |
| **P3 变现达标** | 冲击 YPP（1,000 订阅 + 4,000 小时观看），随后叠加赞助与多平台矩阵分发 | ⏳ 3–6 个月目标 |
