# Bronze & Jade · 工业化视频制作质量标准与防坑总纲（v2.0）

> 本文档是 **Bronze & Jade** 频道所有后续长片（8–18 分钟）与竖版 Shorts 的**硬性质量标准与发布前总门禁**。每一条标准均来自 EP01《都江堰》完整版实战复盘，并已尽可能固化为代码级自动化校验门禁，防止“靠人工记忆”再次踩坑。

---

## 一、十项硬性制作标准（含自动化代码门禁映射）

| # | 维度 | 硬性标准 | 自动化门禁 / 执行位置 |
|:---:|---|---|---|
| **1** | **音频响度（EBU R128）** | 综合响度 **`-14.0 LUFS`**（QC 通过区间 **`-16.5 ~ -12.5 LUFS`**）；真峰值 **`≤ -1.5 dBTP`**（QC 硬顶 `≤ -0.5 dBTP`）。严禁输出 `-20 LUFS` 以下的小声视频（YouTube 只压响不提轻）。 | `04_mix_audio.py`（默认两遍式 `loudnorm`）<br>`06_qc_check.py`（实测 `ebur128` 不达标直接 `FAIL`）<br>`08_render_shorts.py`（Shorts 内置 `-14 LUFS` 与 QC 校验） |
| **2** | **纯净人声与章节轻点缀（Plan A 播客纪录片标准）** | **默认关闭持续合成低频底噪（`pad_level = 0.0`）**，杜绝长时间正弦嗡鸣疲劳；人声启用广播级前级润色（`75Hz` 高通 + `180Hz/+1.2dB` 温暖度 + `3.2kHz/+1.4dB` 清晰度 + `2.4:1` 轻压缩，前级留 `-5.2 dB` 防削波余量），停顿底噪低于 `-48 dBFS`；仅在换章/转折点保留极轻柔青铜钟/古筝点缀（`accent_scale = 0.42`，约比人声低 `24 dB`）。若未来确需铺真实背景音乐，仅限 YouTube Audio Library / CC0 真人纯音乐且严格压至比人声低 **`25–30 dB`**。 | `04_mix_audio.py`（`condition_broadcast_voice`, `pad_level=0.0`, `accent_scale=0.42`）<br>`08_render_shorts.py`（同源纯净人声链 + `pad_level=0.0`） |
| **3** | **史实严谨与绝对化禁区** | **严禁无出处绝对化表述**：禁止随意写 `never stopped`、`0 MIN downtime`、`not a single minute`、`world's oldest`（未加限定语）、`every ancient ... died`、`completely intact`（与正文“存在裂缝/修复”自相矛盾）。所有“世界最古/唯一/零中断”类表述必须核查反例并精确限定（例：伊朗坎儿井更古老、罗马处女水道仍在供水、1933 叠溪地震堰塞湖曾重创都江堰）。 | `validate_plan.py`（`OVERCLAIM_PATTERNS` 自动扫旁白与 `stats_overlay`）<br>`bronze-jade-scriptwriter` Skill Stage 1 |
| **4** | **画面分辨率（原生 1080p）** | 新期数默认画布 **`1920×1080 @ 30fps`**（`new_episode.py` 已默认 1080p），Playwright 叠层（标题卡、徽章、青铜数据卡、底栏）全部原生 1080p 矢量渲染，避免 720p 放软；历史 720p 旧工程如需升级上传母版，必须走“无字幕纯净版单次 `lanczos` 放大 + 原生 1080p ASS 矢量字幕（`CRF 18 / slow / High`）”方案 B。 | `new_episode.py`（默认 `1920×1080`）<br>`render_overlays.cjs`（按 `h/720` 等比缩放）<br>`validate_plan.py`（`<1080p` 触发警告） |
| **5** | **动态镜头与切镜节奏** | 纯画面 `scene` 镜默认启用交替微幅 **Ken Burns 运镜**（推/右摇/拉/左摇，最大幅度 `5.5%`，`1.5×` 超采样防像素抖动），带文字 UI 的镜头（标题/徽章/数据卡/底栏）保持静稳；章节切换自动加 `0.25s` 淡入（第 1 镜严禁淡入，保证 Frame 1 零黑屏）。均镜目标 **`4.0 ~ 5.5s`**，单镜旁白 **`10 ~ 20` 词**（硬顶 `26` 词）；非 `scene_stats` 的 `scene` 镜禁止意外复用同一张图。 | `05_assemble_video.py`（默认 `--motion kenburns`）<br>`validate_plan.py`（均镜 `>5.8s`、单镜 `>20` 词、重复图均报警） |
| **6** | **旁白语速与增量配音** | 目标语速 **`135 ~ 155 WPM`**；CosyVoice3 默认语速 **`1.08×`**（`1.0×` 实测仅 123 WPM 偏慢），默认镜尾留白 `pad_after_sec = 0.22s`。开启逐镜哈希缓存（`audio/lines/tts_cache.json`），后续仅修改 2–3 镜台词时秒级增量补配，无需重跑 25 分钟全片。 | `01_tts_align.py`（默认 `cosyvoice_speed=1.08`, `pad_after_sec=0.22`, 哈希缓存 + `--force-tts`）<br>`validate_plan.py`（`cosyvoice_speed <= 1.0` 报警） |
| **7** | **字幕策略与坐标防遮挡** | **出海双轨策略**：YouTube 长片优先考虑 **无字幕 1080p 母版 + 外挂英文 `.srt`**（可叠加西/葡/印多语种外挂字幕，保留观众开关与平台翻译权限）；如频道定位需常驻硬字幕或投放 Shorts/国内平台，再烧录硬字幕。所有硬字幕必须经 `06_qc_check.py --ass` **数学坐标逐条校验**（确认每条字幕框与 `scene_stats`/`end_footer` 的像素净空 `>= 0`）。 | `07_subtitles.py`（三档高度 `Default/AboveFooter/AboveStats` + 1.5× 自动缩放）<br>`06_qc_check.py --ass`（数学碰撞门禁） |
| **8** | **Shorts 竖版高留存规范** | ① **独立 3 秒开场钩子**：优先通过 `hook_wav` + `hook_text` 配独立开场钩子语音，严禁直接从正片中段无上下文切入（如 `"Over two millennia later..."`）；<br>② **舞台画幅选型**：含三栏宽数据卡的片段用 `stage_aspect: "16:9"`（零裁切），纯动作高燃片段推荐 `stage_aspect: "4:3"`（`1080×810`，竖屏占比 42%+）；<br>③ **纯净无断层人声母带**：直接从纯净 `audio/narration_full.wav` 逐镜切片淡入淡出并走广播级人声 EQ/轻压缩 + `-14.0 LUFS`（默认 `pad_level = 0.0` 零底噪嗡鸣）；<br>④ 叠加层必须 `-loop 1` 全程锁帧；总时长严格 `≤ 60.0s`、`sync_diff ≤ 0.10s`。 | `08_render_shorts.py`（纯净人声链、`-14 LUFS`、4:3/16:9、`hook_wav`、自动 QC）<br>`render_shorts_overlay.cjs` |
| **9** | **质检报告诚信规范** | 交付报告（`walkthrough.md`）严禁写无法证明的绝对化断言（如“全片 32,067 帧零重叠”）。必须如实区分：**① 程序化校验范围**（如 `06_qc_check.py --ass` 逐条校验 `223/223` 字幕坐标净空 `+X px`、实测 `I=-14.0 LUFS`）；**② 人工抽帧复核范围**（如 `12 格全片联系表 + 3 帧 1:1 原像素局部复检`）。 | 人工 + `06_qc_check.py` 原始输出直贴报告 |
| **10** | **账号隔离、原创合规与 Git 治理** | ① **频道严格隔离**：Bronze & Jade 绑定专属独立频道 **`@BronzeAndJade`**（`sau` 别名 **`BronzeAndJade`**），**严禁误用科技频道 `FrontierTechExplainer`**；<br>② **YouTube 原创度护城河（Inauthentic Content 防护）**：每期必须保留一手史料出处、个人克隆声纹、专属代码动效/3D 片段与人工审片精修记录，拒绝纯批量模板搬运；<br>③ **Git 大文件红线**：单文件超 50 MB 即告警、100 MB 直接拒推。未来大体积 MP4 统一放网盘/GitHub Release 或迁移 **Git LFS**，`.gitignore` 永久排除 `*_1080p_upload.mp4`、`build_segs/`、`rendered_plates/`、`audio/` 与 Shorts 临时叠层。 | `.gitignore` + 发布前人工确认清单 |

---

## 二、真实复盘案例（EP01《都江堰》踩过的坑，后续零容忍）

| 复盘发现的问题 | 后果 | 已固化的永久防线 |
|---|---|---|
| 混音仅做峰值归一化，实测响度 **`-21.5 LUFS`** | 比 YouTube 标准低 `7.5 dB`，观众切进来明显觉得声音太小而划走 | `04_mix_audio.py` 内置两遍式 `-14 LUFS`；`06_qc_check.py` 实测低于 `-16.5 LUFS` 直接报错 |
| 沿用国内短视频 `pad_level = 0.075` 持续正弦低频底噪 | 经 `-14 LUFS` 推高后，停顿间隙嗡鸣达 `-23 dBFS`（仅比人声低 `10.3 dB`），听感浑浊抢麦 | 确立 **Plan A 纯净播客纪录片标准**：`04_mix_audio.py` 与 `08_render_shorts.py` 永久默认 `pad_level = 0.0` + 广播级人声 EQ/轻压缩 + 极轻柔章节转场钟声（`accent_scale = 0.42`） |
| 旁白/卡片出现 `never stopped`、`0 MIN FLOW DOWNTIME`、`world's oldest`、`Rome died` | 被懂历史/工程的欧美观众在评论区集中挑刺（1933 叠溪地震堰塞湖、伊朗坎儿井、罗马处女水道） | `validate_plan.py` 新增 `OVERCLAIM_PATTERNS`；`bronze-jade-scriptwriter` 强制核查反例 |
| 134 镜全静态硬切 + 均镜 `7.03s` + 语速 `123 WPM` | 17 分钟近似静态幻灯片，完播率天花板受限 | `05_assemble_video.py` 默认交替 Ken Burns + 章节淡入；`01_tts_align.py` 默认 `1.08×` + `0.22s` 留白；`validate_plan.py` 收紧至 `5.8s/镜` 与 `20词/镜` |
| FFmpeg 叠加透明 PNG 忘记 `-loop 1` | Shorts 顶栏标题与底部 CTA 在第 1 帧后消失 | 已修复并写入 `08_render_shorts.py`，强制要求肉眼抽检 4 帧质检条 |
| 文档手误写错参数（`--masters-only` / `--force`）且写错频道账号 | 后续照抄文档执行直接报错，甚至误发到科技频道 | 文档所有命令必须与脚本 `argparse` 逐字核对；账号未注册前统一用 `<BRONZE_JADE_ACCOUNT>` 占位符 |

---

## 三、单期发布前 8 项终检清单（Pre-Flight Checklist）

在真正执行上传前，逐条打勾确认：
- [ ] `validate_plan.py episodes/<ep> --strict` 通过，无未核实的绝对化史实宣称；
- [ ] 人工核查全部分章 Contact Sheet，无多主角分身、无 AI 乱码文字；
- [ ] `06_qc_check.py` 输出 `VERDICT: PASS`，且实测 `Loudness` 在 **`-16.5 ~ -12.5 LUFS`**、True Peak `≤ -0.5 dBTP`、`Frame 1 mean_luma >= 20`、`sync_diff <= 0.15s`；
- [ ] 若烧录硬字幕，`06_qc_check.py --ass` 报告 `0 overlaps`，且人工抽查 3 帧确认字边锐利；
- [ ] `youtube_desc.txt` 时间戳严格对齐真实 `storyboard_cosyvoice.json`，导语无绝对化夸大；
- [ ] 3 条 Shorts 全部 `QC=PASS`（`1080×1920`、`≤ 60s`、`-14 LUFS`），且 4 帧质检条均确认顶栏/底栏/字幕无遮挡；
- [ ] 明确选择 YouTube 字幕模式（无字幕 1080p + 多语种外挂 SRT，或硬字幕版）并核对目标账号确认为 **Bronze & Jade 独立账号**；
- [ ] `git status` 检查无超过 50 MB 的未追踪或误暂存临时大文件。
