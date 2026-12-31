# 成片交付与发布报告 · Bronze & Jade EP03

> **篇目主题**：《The 970-Year-Old Wooden Skyscraper That Survived 40 Earthquakes》（应县木塔 · 6 章 144 镜 · 原生 1080p v2.0 + Plan A 纯净人声正式版）  
> **频道定位**：Bronze & Jade（`@BronzeAndJade` · 英文古代历史、古代生存与古代工程纪录片）  
> **交付日期**：2026-12-31 ｜ **最终质检结论**：✅ **v2.0 全项 PASS（建筑精度纵剖面 + 30fps 木塔地震晃动/斗拱摩擦动画 + 原生 1080p + Plan A 纯净人声 `-14.0 LUFS` + `207/207` ASS 零重叠 + 3 条 `-14.0 LUFS` 竖屏 Shorts）**

---

## 一、成片技术指标与交付物（v2.0 正式首发版）

| 项目 | 交付规格 / 实测数值 |
|---|---|
| **无字幕原生 1080p 母版（YouTube 主推：配外挂 SRT 支持全球多语翻译）** | [final_ep03_yingxian_pagoda.mp4](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/out/final_ep03_yingxian_pagoda.mp4)（**249.93 MB**，`2,123 kbps`） |
| **带硬字幕原生 1080p 成片（常驻字幕 / 备选发布）** | [final_ep03_yingxian_pagoda_subtitled.mp4](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/out/final_ep03_yingxian_pagoda_subtitled.mp4)（**258.42 MB**，`2,201 kbps`） |
| **独立外挂字幕文件** | [final_ep03_yingxian_pagoda.srt](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/out/final_ep03_yingxian_pagoda.srt)（207 条字幕块，覆盖 144/144 镜，单行 ≤ 48 字符，双行上限） |
| **视频画面规格** | **原生 `1920×1080`**（16:9 Full HD）、`30 fps`、`H.264 (High)`、总帧数 **27,114 帧**；纯画面 `scene` 全部启用交替 1.5× 超采样 Ken Burns 运镜 + 章节 0.25s 淡入 |
| **精确成片时长与语速** | **15:04**（`903.80s`；1,905 词，`CosyVoice3 @ 1.08×`） |
| **音频母带与响度实测（Plan A 纯净播客风）** | `AAC 44.1 kHz 2ch 192 kbps`；CosyVoice3 真人英文克隆 + 广播级人声 EQ/轻压缩（`pad=0` 零底噪嗡鸣，停顿底噪 **`-47.4 dBFS`**，人声信噪差 **`34.1 dB`**）+ 极轻章节青铜钟点缀（`0.42×`）+ 两遍式 EBU R128 标准化：**实测 `I = -14.0 LUFS`、`LRA = 3.5 LU`、`Peak = -1.3 dBFS`**（PASS）；`sync_diff = 0.084s` |
| **第 1 帧亮场校验** | `Frame 1 mean_luma = 73.1`（雷电地震暴风雪满幅震撼标题卡，零黑屏、零延迟淡入） |
| **字幕防遮挡数学校验** | `06_qc_check.py --ass` 逐条校验 **`207/207` 条原生 1080p 字幕坐标（`PlayResY=1080`）：`0 overlaps`，最小 UI 净空 `+6px`** |
| **双规格高清封面** | 16:9 YouTube 爆款封面：[cover_16x9.jpg](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/out/cover_16x9.jpg)（`1280×720`, 189 KB）<br>3:4 竖版黄金安全区封面：[cover_3x4.jpg](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/out/cover_3x4.jpg)（`1080×1440`, 215 KB） |
| **3 条 9:16 竖版引流 Shorts（全员 Plan A 纯净人声 `-14.0 LUFS`）** | [short01_zero_nails_dougong.mp4](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/out/shorts/short01_zero_nails_dougong.mp4)（55.93s, 9.73 MB, PASS）<br>[short02_200_artillery_shells.mp4](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/out/shorts/short02_200_artillery_shells.mp4)（40.66s, 8.23 MB, PASS）<br>[short03_1935_renovation_mistake.mp4](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/out/shorts/short03_1935_renovation_mistake.mp4)（40.55s, 8.35 MB, PASS）<br>清单与文案：[shorts_manifest.json](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/out/shorts/shorts_manifest.json) · [shorts_hooks.md](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/shorts_hooks.md) |
| **代码级纵剖面与地震动画脚本** | [render_ep03_cutaway_master.cjs](file:///D:/work_file/ai_video/ai_video/pipeline/render_ep03_cutaway_master.cjs)（精确“明五暗四”9 层建筑剖面）· [render_pagoda_seismic_anim.cjs](file:///D:/work_file/ai_video/ai_video/pipeline/render_pagoda_seismic_anim.cjs)（原生 1080p 30fps 双阶段剪切晃动 + 斗拱摩擦耗能动画） |
| **剧本、调研与时间轴资产** | [script_plan.json](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/script_plan.json) · [storyboard_cosyvoice.json](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/storyboard_cosyvoice.json) · [research_notes.md](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/research_notes.md) · [outline.md](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/outline.md) |
| **YouTube 校准简介** | [youtube_desc.txt](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/youtube_desc.txt)（已按 `storyboard_cosyvoice.json` 精确校准 7 段章节时间戳） |
| **全片 12 格抽帧质检表** | [qc_final_ep03_yingxian_pagoda_subtitled_contact_sheet.jpg](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/out/qc_final_ep03_yingxian_pagoda_subtitled_contact_sheet.jpg) |

---

## 二、核心章节抽帧质检图集

````carousel
![全片 12 格自动化抽帧质检总览（t=00:00 至 t=15:04）：首帧标题卡、暗层斜撑、斗拱数据卡与终章全检通过](out/qc_final_ep03_yingxian_pagoda_subtitled_contact_sheet.jpg)
<!-- slide -->
![YouTube 16:9 高清爆款封面（1280×720）：1056 AD · ZERO NAILS · 40 QUAKES](out/cover_16x9.jpg)
<!-- slide -->
![短视频 3:4 黄金安全区竖版封面（1080×1440）：WOODEN SKYSCRAPER 居中锁定不裁切](out/cover_3x4.jpg)
<!-- slide -->
![全部 135 张分镜 Contact Sheet 总览表（6 镜人工定点精修后 100% 达标）](out/frames_contact_sheet.jpg)
````

---

## 三、规范遵守与技术亮点

1. **建筑级精确纵剖面 + 原生 1080p 30fps 木塔地震晃动/斗拱摩擦耗能动画**：
   - AI 绘图极难一次画准应县木塔真实的“明五暗四”9 层内部结构；本期专门用 SVG 手绘矢量脚本 [render_ep03_cutaway_master.cjs](file:///D:/work_file/ai_video/ai_video/pipeline/render_ep03_cutaway_master.cjs) 精准复刻底层夹泥墙 + 浮放石础 + 5 层大殿 + 4 层交叉斜撑暗层 + 六重飞檐斗拱 + 铁刹八链；
   - [render_pagoda_seismic_anim.cjs](file:///D:/work_file/ai_video/ai_video/pipeline/render_pagoda_seismic_anim.cjs) 逐水平条带实时计算一阶柔性剪切晃动曲线（`Phase 1` 突出 4 层翡翠绿暗层斜撑与石础浮放隔震；`Phase 2` 突出 ~480 组斗拱节点琥珀色摩擦耗能热火花与重力归中），完美复用于正片与 Short 01。
2. **首轮 95.6% 合格率 + 6 镜定点精修闭环**：
   - 7 张母图 → 135 张 FLUX.2 Klein 4B 双参考分镜（新青铜玉璧斗笠主角全程零串帽，RTX 5060 Ti 8GB 生图成本 **\$0**）→ 6 张分章 Contact Sheet 人工审核 → 仅 6 镜精修（`s030/s090/s095` 清零分身、`s005/s016` 锁定阳台站位、`s053` 比例修正），复检全部达标。
3. **Plan A 纯净播客广播人声首期原生落地**：
   - 彻底消除旧版持续低频合成嗡鸣，实测停顿底噪 **`-47.4 dBFS`**、信噪差 **`34.1 dB`**、综合响度 **`I = -14.0 LUFS` / `Peak = -1.3 dBFS`**，3 条 Shorts 全员 **`I = -14.0 LUFS`**。
4. **严谨史实与反绝对化边界**：
   - 严格表述为“现存最高最古纯木多层佛塔”（避免误称人类史上最高木建筑）；如实指出屋顶 10 米铸铁塔刹与 8 条铁链为“零铁钉木构架之外的刻意金属避雷稳固设计”；1935 年拆除夹泥墙致二层扭转倾斜超 50 厘米与 2056 千年节点均核查自学术文献与梁思成 1933 实测史料。

---

## 四、多平台一键发布文案（全套宣发包）

### A 套：YouTube 出海主频道包（Bronze & Jade `@BronzeAndJade`）

- **主标题（63 字符）**：
  ```text
  The 970-Year-Old Wooden Skyscraper That Survived 40 Earthquakes
  ```
- **精确校准 7 段章节时间戳**（已写入 [youtube_desc.txt](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/youtube_desc.txt)）：
  - `00:00` - The 1305 Earthquake & The 67.3m Wooden Tower (1056 AD)
  - `02:13` - Act I: The Hidden Skeleton — 5 Visible Stories, 4 Secret X-Brace Floors
  - `04:48` - Act II: Dougong — 54 Types of Zero-Nail Seismic Shock Absorbers
  - `07:03` - Animated Cutaway: Seismic Shockwave & Dougong Friction Damping
  - `07:27` - Act III: Lightning Chains, 40 Quakes & 200 Artillery Shells (1926)
  - `09:59` - Act IV: The 1935 Renovation Mistake & 50 cm Second-Floor Tilt
  - `12:29` - Act V: Timeless Physics & Counting Down to 2056
- **YouTube `sau` 一键上传命令**（代理 `127.0.0.1:7897`；别名 **`BronzeAndJade`**，推荐优先上传无字幕原生 1080p 母版 + 后台挂 [SRT](file:///D:/work_file/ai_video/ai_video/episodes/ep03_yingxian_pagoda/out/final_ep03_yingxian_pagoda.srt)）：
  ```powershell
  cd D:\work_doc\CapCutDemo\YouTubeVideo\social-auto-upload
  sau youtube upload-video `
    --account BronzeAndJade `
    --file "D:\work_file\ai_video\ai_video\episodes\ep03_yingxian_pagoda\out\final_ep03_yingxian_pagoda.mp4" `
    --thumbnail "D:\work_file\ai_video\ai_video\episodes\ep03_yingxian_pagoda\out\cover_16x9.jpg" `
    --title "The 970-Year-Old Wooden Skyscraper That Survived 40 Earthquakes" `
    --descf "D:\work_file\ai_video\ai_video\episodes\ep03_yingxian_pagoda\youtube_desc.txt" `
    --tags "Ancient Engineering,Yingxian Pagoda,Wooden Skyscraper,Dougong,Seismic Engineering,Ancient China,Architecture History,Bronze and Jade,Liao Dynasty" `
    --visibility public
  ```

### B 套：国内短视频与图文备用宣发包

#### 1. 快手（`ks` · 严格 ≤ 3 标签）
```text
【970年没用一根铁钉，应县木塔凭什么扛住40次地震和200发炮弹？】公元1056年辽代建成的应县木塔高67.3米，相当于现代20层高楼，纯木构架零铁钉屹立近千年！15分钟硬核结构拆解：① 外观5层，内部竟藏4层“交叉斜撑暗层”，早现代摩天大楼900年玩转套筒结构；② 54种约480组斗拱化作摩擦减震弹簧，强震来袭靠微小滑移耗散能量；③ 1926年硬扛200多发炮弹、两根主柱被打断仍不倒；④ 却在1935年因一次好心“拆泥墙换花格亮窗”导致二层严重倾斜超50厘米！ #应县木塔 #古代工程 #硬核科普
```

#### 2. 微信视频号 / B站 / 抖音
- **硬核爆款标题**：`40次地震和200发炮弹都没打倒它，为什么1935年一次“好心修缮”差点毁掉应县木塔？`
- **黄金开场白（Hook）**：1305 年晋北强震连晃七天，周围砖石房屋大批倒塌，唯独这座 67.3 米高的纯木佛塔“咔吱”摇晃着活了下来——它甚至还比意大利比萨斜塔早建整整一百年。
- **核心看点要点**：
  - 为什么数檐口是 5 层，里面却偷偷藏着 9 层（明五暗四）？
  - 零铁钉木构架、浮放石柱础与 54 种斗拱如何在地震中“以柔克刚”？
  - 零铁钉木塔顶部唯一的金属——10 米铁刹和 8 条铁链如何避雷防风？
  - 为什么说 1935 年拆夹泥墙是教科书级的“切斯特顿栅栏”工程教训？
- **高赞置顶互动评论**：
  > 2056 年应县木塔就要迎来 1,000 岁生日了。如果你是总工程师，面对二层倾斜超 50 厘米、但拆开可能再也拼不回去的九百七十岁榫卯谜题，你会选“原位微创支撑”还是“落架大修”？评论区聊聊！
- **推荐标签**：`#应县木塔 #斗拱 #中国古建筑 #抗震工程 #硬核科普 #古代黑科技`（抖音取前 4 个）

#### 3. 小红书 / 知乎（图文速记卡备用）
- **专栏标题**：`早现代摩天大楼 900 年：应县木塔如何用三项结构力学原理熬过 970 年地震与炮火？`
- **核心干货速记卡（4 张）**：
  1. **卡 1 · 套筒暗层**：明五暗四（9 层），`24 外柱 + 8 内柱 = 32 主柱`，4 层暗层塞满交叉木斜撑充当刚性腰桁架。
  2. **卡 2 · 摩擦耗能**：54 种约 480 组无钉斗拱 + 浮放石柱础，地震时通过微小滑移把动能转化为摩擦热。
  3. **卡 3 · 抗雷与冗余**：10 米铸铁塔刹 + 8 条铁链兼顾避雷与拉索抗风；1926 年 200 余发炮弹打断两柱后由八角圈梁重分配荷载。
  4. **卡 4 · 1935 教训**：拆除上部夹泥剪力墙造成“软弱二层”刚度突变，扭转倾斜 `>50 cm`——永远不要在不懂原理前拆除老结构。
- **话题 Tag**：`#应县木塔 #中国古建筑 #结构工程 #榫卯 #硬核科普 #历史冷知识`
