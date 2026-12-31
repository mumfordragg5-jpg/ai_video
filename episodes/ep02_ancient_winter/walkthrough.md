# 成片交付与发布报告 · Bronze & Jade EP02

> **篇目主题**：《How People Survived -30°C Winters in Ancient China (No Coal, No Glass)》（古代北方寒冬生存 · 6 章 144 镜 · 原生 1080p v2.0 正式版）  
> **频道定位**：Bronze & Jade（`@BronzeAndJade` · 英文古代历史、古代生存与古代工程纪录片）  
> **交付日期**：2026-12-31 ｜ **最终质检结论**：✅ **v2.0 全项 PASS（新青铜玉璧斗笠主角首秀 + 原生 1080p + Ken Burns + `-14.0 LUFS` + `163/163` ASS 坐标零重叠 + 3 条 `-14.0 LUFS` 竖屏 Shorts）**

---

## 一、成片技术指标与交付物（v2.0 正式首发版）

| 项目 | 交付规格 / 实测数值 |
|---|---|
| **无字幕原生 1080p 母版（YouTube 主推：配外挂 SRT 支持全球多语翻译）** | [final_ep02_ancient_winter.mp4](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/out/final_ep02_ancient_winter.mp4)（**238.64 MB**，`2,074 kbps`） |
| **带硬字幕原生 1080p 成片（常驻字幕 / 备选发布）** | [final_ep02_ancient_winter_subtitled.mp4](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/out/final_ep02_ancient_winter_subtitled.mp4)（**245.33 MB**，`2,138 kbps`） |
| **独立外挂字幕文件** | [final_ep02_ancient_winter.srt](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/out/final_ep02_ancient_winter.srt)（163 条字幕块，覆盖 144/144 镜，单行 ≤ 48 字符，双行上限） |
| **视频画面规格** | **原生 `1920×1080`**（16:9 Full HD）、`30 fps`、`H.264 (High)`、总帧数 **26,400 帧**；纯画面 `scene` 全部启用交替 1.5× 超采样 Ken Burns 运镜 + 章节 0.25s 淡入 |
| **精确成片时长与语速** | **14:40**（`880.00s`；1,879 词，`CosyVoice3 @ 1.08×`，平均 `6.1s/镜`含气口留白） |
| **音频母带与响度实测（Plan A 纯净播客风）** | `AAC 44.1 kHz 2ch 192 kbps`；CosyVoice3 真人英文克隆 + 广播级人声 EQ/轻压缩（`pad=0` 零底噪嗡鸣，停顿底噪 `-51.3 dBFS`）+ 极轻章节青铜钟点缀（`0.42×`）+ 两遍式 EBU R128 标准化：**实测 `I = -14.0 LUFS`、`LRA = 3.1 LU`、`Peak = -1.3 dBFS`**（PASS）；`sync_diff = 0.010s` |
| **第 1 帧亮场校验** | `Frame 1 mean_luma = 103.9`（首帧即满幅震撼标题卡，零黑屏、零延迟淡入） |
| **字幕防遮挡数学校验** | `06_qc_check.py --ass` 逐条校验 **`163/163` 条原生 1080p 字幕坐标（`PlayResY=1080`）：`0 overlaps`，最小 UI 净空 `+6px`** |
| **双规格高清封面** | 16:9 YouTube 爆款封面：[cover_16x9.jpg](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/out/cover_16x9.jpg)（`1280×720`, 228 KB）<br>3:4 竖版黄金安全区封面：[cover_3x4.jpg](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/out/cover_3x4.jpg)（`1080×1440`, 245 KB） |
| **3 条 9:16 竖版引流 Shorts（全部 `-14.0 LUFS` + 连续氛围底噪）** | [short01_oiled_paper_windows.mp4](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/out/shorts/short01_oiled_paper_windows.mp4)（52.53s, 10.19 MB, PASS）<br>[short02_heated_kang_bed.mp4](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/out/shorts/short02_heated_kang_bed.mp4)（50.43s, 7.88 MB, PASS）<br>[short03_hot_water_wife.mp4](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/out/shorts/short03_hot_water_wife.mp4)（50.60s, 8.47 MB, PASS）<br>清单与文案：[shorts_manifest.json](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/out/shorts/shorts_manifest.json) · [shorts_hooks.md](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/shorts_hooks.md) |
| **代码级工程动画脚本** | [render_kang_anim.cjs](file:///D:/work_file/ai_video/ai_video/pipeline/render_kang_anim.cjs)（原生 1080p 30fps 双阶段火炕热循环剖面动画：晚饭蓄热 → 午夜辐射） |
| **剧本、调研与时间轴资产** | [script_plan.json](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/script_plan.json) · [storyboard_cosyvoice.json](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/storyboard_cosyvoice.json) · [research_notes.md](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/research_notes.md) · [outline.md](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/outline.md) |
| **YouTube 校准简介** | [youtube_desc.txt](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/youtube_desc.txt)（已按 `storyboard_cosyvoice.json` 精确校准 8 段章节时间戳） |
| **全片 12 格抽帧质检表** | [qc_final_ep02_ancient_winter_subtitled_contact_sheet.jpg](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/out/qc_final_ep02_ancient_winter_subtitled_contact_sheet.jpg) |

---

## 二、核心章节抽帧质检图集

````carousel
![全片 12 格自动化抽帧质检总览（t=00:00 至 t=14:40）：首帧标题卡、火炕热循环、油纸窗、地窖与终章全检通过](out/qc_final_ep02_ancient_winter_subtitled_contact_sheet.jpg)
<!-- slide -->
![YouTube 16:9 高清爆款封面（1280×720）：-30°C NO COAL · NO GLASS + 新版青铜玉璧斗笠主角](out/cover_16x9.jpg)
<!-- slide -->
![短视频 3:4 黄金安全区竖版封面（1080×1440）：核心悬念大字与暴风雪农院居中锁定，九宫格零裁切](out/cover_3x4.jpg)
<!-- slide -->
![全部 133 张分镜 Contact Sheet 总览表（9 镜人工定点精修后 100% 达标）](out/frames_contact_sheet.jpg)
````

---

## 三、规范遵守与技术亮点

1. **新官方吉祥物全片首秀（100% 原创识别度 + 角色零串帽）**：
   - 本期是频道升级 **青铜纹斗笠 + 中央绿玉璧徽章微笑火柴人**（[protagonist_single.jpg](file:///D:/work_file/ai_video/ai_video/assets_shared/character/protagonist_single.jpg)）后的首部长片；
   - 通过「7 空景母图（Z-Image Turbo NVFP4）→ 4 镜主角一致性冒烟验证 → 129 镜 FLUX.2 Klein 4B 双参考批量生成 → 6 章全量 Contact Sheet 人工审核 → 9 镜定点精修（修复 `s115` 双人克隆、`s040` 长者坐姿、`s064` 手部误火苗及 `s030/s031/s139` 剖面烟火对齐）」全闭环，本地 RTX 5060 Ti 8GB 生图成本 **\$0**，133/133 镜高度统一。
2. **首帧震撼标题卡与开场旁白无缝联动**：
   - 第 1 帧（`mean_luma = 103.9`）满幅呈现 `ANCIENT WINTER / -30°C • NO COAL • NO GLASS`，同步响起第一句英文旁白（*"At minus thirty degrees, northern China's winter wind froze wet ink on the brush."*），前 3 秒零黑屏直接抛矛盾。
3. **代码级原生 1080p 30fps 火炕热循环工程动画（`render_kang_anim.cjs`）**：
   - 按 `m7_kang_cross_section.jpg` 实测像素精准标定 3 条贝塞尔烟道曲线与灶膛/砖柱/烟囱坐标；
   - **Phase 1（`EVENING DINNER • CHARGING THE KANG`）**：高温橙红烟气从灶膛绕过火龙砖柱慢速流向烟囱并逐渐降温排灰，同时砖体蓄热发光；
   - **Phase 2（`MIDNIGHT • RADIANT THERMAL BATTERY`）**：灶火熄灭、粘土风门关闭，蓄热炕面以 `35–40°C` 持续向上辐射柔波暖流，所有标签严格避让右侧烟囱与底部字幕带。
4. **v2.0 全自动门禁实测达标**：
   - 响度与同步：长片 **`I = -14.0 LUFS / Peak = -1.2 dBFS / sync_diff = 0.010s`**；3 条 Shorts 全部 **`I = -14.0 LUFS`** 且采用独立 `narration_full.wav` + 全程无断层环境底噪重建；
   - 字幕坐标：1080p 原生矢量 ASS 经 `06_qc_check.py --ass` 逐条数学校验 **`163/163` 零重叠**，且所有中式专名（`Kang / huolong / chuangzhi / huopen / tangpozi / luhua / Qimin Yaoshu / suancai / Qingming / Kaifeng`）均通过 `tts_text` 音译层自然朗读。
5. **史实防踩坑与反绝对化严谨把关**：
   - 严格区分北宋都市（汴京烧煤）与北方偏远农村（烧谷草/高粱秆/枯枝）；
   - 明确 1100 AD 无玉米/土豆等美洲作物、且棉衣尚未在北方普及（客观呈现丝绵 / 羊皮 / 芦花三档保暖体系）；
   - 全部热效率（`36–64%` vs 敞口壁炉 `10–20%`）与窖藏酸菜史料均锚定《齐民要术》与建筑热工论文，通过 `validate_plan.py --strict` 零警告零报错。

---

## 四、多平台一键发布文案（全套宣发包）

### A 套：YouTube 出海主频道包（主发平台 · Bronze & Jade `@BronzeAndJade`）

- **主标题（70 字符，严控 < 100 字符）**：
  ```text
  How People Survived -30°C Winters in Ancient China (No Coal, No Glass)
  ```
- **精确校准章节时间戳**（已写入 [youtube_desc.txt](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/youtube_desc.txt)）：
  - `00:00` - -30°C With No Coal & No Glass
  - `00:50` - October Countdown: Siberian High-Pressure Winds
  - `02:07` - Act I: The Heated Kang Thermal Battery (Huolong Flues)
  - `03:15` - Animated Cutaway: How the Kang Charges & Radiates
  - `04:30` - Act II: Paper Armor — Oiled Mulberry Windows (Chuangzhi)
  - `06:50` - Act III: The Silent Killer, Charcoal & The Song Hot-Water Wife
  - `09:26` - Act IV: Pre-Cotton Clothing & Deep-Earth Root Cellars
  - `12:02` - Act V: Three Deadly Winter Mistakes & Spring Thaw
- **推荐标签（Tags）**：
  ```text
  Ancient China,Ancient Engineering,History Documentary,Survival History,Chinese Kang,Bronze and Jade,Thermal Engineering,Song Dynasty,How People Lived,Historical Survival
  ```
- **YouTube `sau` 一键上传/定时排期命令模板**（使用本地代理 `127.0.0.1:7897`；专属别名 **`BronzeAndJade`**，推荐优先上传无字幕原生 1080p `final_ep02_ancient_winter.mp4` + 后台挂 `final_ep02_ancient_winter.srt`；如需硬字幕版则改传 `final_ep02_ancient_winter_subtitled.mp4`）：
  ```powershell
  cd D:\work_doc\CapCutDemo\YouTubeVideo\social-auto-upload
  sau youtube upload-video `
    --account BronzeAndJade `
    --file "D:\work_file\ai_video\ai_video\episodes\ep02_ancient_winter\out\final_ep02_ancient_winter.mp4" `
    --thumbnail "D:\work_file\ai_video\ai_video\episodes\ep02_ancient_winter\out\cover_16x9.jpg" `
    --title "How People Survived -30°C Winters in Ancient China (No Coal, No Glass)" `
    --descf "D:\work_file\ai_video\ai_video\episodes\ep02_ancient_winter\youtube_desc.txt" `
    --tags "Ancient China,Ancient Engineering,History Documentary,Survival History,Chinese Kang,Bronze and Jade,Thermal Engineering,Song Dynasty" `
    --visibility public
  ```
- **3 条配套 Shorts 标题与置顶钩子**：详见 [shorts_hooks.md](file:///D:/work_file/ai_video/ai_video/episodes/ep02_ancient_winter/shorts_hooks.md)。

---

### B 套：国内短视频与图文社区宣发包（备用同步分发）

> [!NOTE]
> 执行国内 MatrixMedia 分发时务必使用国内原生宽带直连并加 `--no-proxy-server`；**跳过小红书自动化视频上传**（图文文案资产留存备用）。

#### 1. 快手（`ks` · 严格遵循「【大标题】+ 痛点悬念 + 硬核要点 + 严格 ≤ 3 标签」）
```text
【零下30℃没煤没玻璃，宋代北方人靠一张纸和土炕怎么熬过冬天？】一千年前没有暖气片、没有平板玻璃，甚至棉衣都还没普及，面对持续五个月的西伯利亚寒潮，北方农家却能把屋里过成“保温杯”！14分钟硬核拆解：① 连灶火炕靠“火龙”砖道把热效率拉到36%–64%，一捆谷草既做晚饭又让炕面整夜保持35–40℃；② 桑皮油纸糊在双面细窗格上，秒变原始双层中空保温窗；③ 密闭炭盆暗藏一氧化碳杀机，宋人发明无烟“汤婆子”次日还能洗脸；④ 冻土线下深地窖+酸菜发酵，零电费扛过漫长寒冬！ #古代生存 #硬核科普 #中国古建筑
```

#### 2. 微信视频号 / B站 / 抖音
- **硬核爆款标题**：`零下30℃没有暖气、玻璃和棉衣？拆解古代北方农家的热力学防寒系统！`
- **黄金开场白（Hook）**：公元 1100 年的北方冬天，泼水成冰、毛笔蘸墨都会在半空冻住。没有暖气片、没有一块透明玻璃，农村连煤都运不进来——可几千万户农家不仅活了下来，还能在薄薄一层窗纸后面安稳入睡。
- **核心看点要点**：
  - **热蓄能电池（火炕）**：为什么敞口壁炉浪费 80% 热量，而连灶“火龙”烟道能抓住 36%–64% 的热能并整夜保持 35–40℃？
  - **纸做的防风装甲（窗纸）**：为什么北方要糊在木窗格**外侧**，甚至双面糊纸造出“原始双层中空玻璃”空气层？
  - **无声杀手与零烟神发明**：封死门窗后炭盆如何产生致命一氧化碳？宋代“汤婆子”如何一举两得解决暖被+清晨洗脸？
  - **棉衣普及前的保暖阶梯与地窖生存**：丝绵、羊皮、芦花衣的空气隔热法则，以及《齐民要术》记载的深地窖与酸菜维生素保卫战。
- **推荐标签**：`#古代黑科技 #硬核科普 #古代生存 #中国火炕 #热力学 #历史纪录片`（抖音取前 4 个）
- **高赞置顶互动评论**：
  > 很多人觉得古人冬天冷是因为“技术落后”，其实看完才发现：现代供暖是用暴力能耗去加热整间空屋子，而古人是把每一份热量精准送到人身上（炕、被窝、手炉）。你最震撼的是“油纸双面窗”还是“一捆谷草既做饭又暖床”？评论区聊聊！

#### 3. 小红书 / 知乎（极客图文速记卡备用）
- **专栏标题**：`零下 30℃ 无煤无玻璃无棉衣：为什么说中国古代北方民居是一套顶级低成本热力学系统？`
- **核心干货速记卡（4 张）**：
  1. **卡 1 · 热蓄能**：连灶火炕（`36–64%` 热效率 vs 敞口壁炉 `10–20%`），粘土砖慢吸慢放，午夜表面 `35–40°C`。
  2. **卡 2 · 气密层**：长纤维桑皮纸 + 桐油封孔 + 细密木窗格抗风 + 双面糊纸锁静止空气 + 高门槛厚棉帘挡冷风贴地灌入。
  3. **卡 3 · 控毒与微供暖**：炭盆必先户外引燃 + 顶窗留一指缝通风；宋代铜制“汤婆子”沸水暖床 + 灰埋手炉控氧慢燃 4 小时。
  4. **卡 4 · 热量与三陷阱**：无棉时代靠丝绵/羊皮/芦花锁空气；深地窖（冻土线下恒温）+ 酸菜补维 C；防湿鞋（水导热是空气 25 倍）、清烟道、防三月倒春寒。
- **认知反差金句**：`不要加热天花板，直接加热床；用纸锁住静止空气，把食物藏进冻土线下。`
- **话题 Tag**：`#古代智慧 #中国古建筑 #热力学 #硬核科普 #历史冷知识 #生存智慧`
