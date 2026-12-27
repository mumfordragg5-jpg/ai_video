# Bronze & Jade · 工业化视频生产 SOP 与技术规范

本文档沉淀了从逆向拆解 *The Shelter Log* 到跑通首条《都江堰》样片的全部工程协议、提示词模板与踩坑经验，确保每一期 12–18 分钟正式长片都能稳定复制同等品质。

---

## 一、`script_plan.json` 完整协议说明

每期工程位于 `episodes/<ep_id>/`，核心输入文件为 `script_plan.json`（由 `pipeline/new_episode.py` 一键生成骨架）：

### 顶层字段
| 字段 | 示例 | 说明 |
|---|---|---|
| `episode_id` | `"ep01_dujiangyan_pilot"` | 目录名与唯一标识 |
| `channel` | `"BRONZE & JADE"` | 频道品牌名 |
| `width` / `height` / `fps` | `1280` / `720` / `30` | 输出分辨率与帧率（正片可改 `1920x1080`） |
| `kokoro_voice` | `"am_michael"` | 推荐：`am_michael`（沉稳美式）、`bm_george`（英式纪录片） |
| `kokoro_speed` | `1.12` | 经实测 `1.10–1.15` 节奏最抓人（`0.96` 会略显拖沓） |
| `cover` | `{ year_text, badge_text, ... }` | 驱动 `render_overlays.cjs` 自动生成 16:9 与 3:4 双封面 |

### 镜头 `shots[]` 支持的 `visual_type`
| 类型 | 效果说明 | 必填字段 |
|---|---|---|
| `title_scene` | **第 1 帧满幅醒目主标题卡**（严禁黑屏淡入） | `image_file`, `title_overlay` |
| `scene` | 标准手绘分镜，可选左上角 `badge` 时间地标牌 | `image_file`, 可选 `badge` |
| `diagram` | 工程原理图；若设置 `custom_anim_script` 则调用 30fps 连续动画脚本 | `image_file`, 可选 `diagram_labels` 或 `custom_anim_script` |
| `diagram_continuation` | 与前一镜共享连续动画时设为 `merged_into_prev: true` | `merged_into_prev: true` |
| `scene_stats` | **实景连续推近 + 底部三联指标条**（替代僵硬 PPT 数据页） | `image_file`, `stats_overlay` |
| `video_clip` | 嵌入 Three.js / Blender 渲染的 3D 动态高潮片段（自动变速贴合语音时长） | `video_source`, `clip_start_sec`, `clip_end_sec` |
| `end_scene` | 终章全景，带左上角 `badge`、底部 `end_footer` 与末尾 0.45s 柔和淡出 | `image_file`, `end_footer` |

### 发音校正字段 `tts_text`
中文历史人名、地名与工程术语直接交给英文 TTS 常会误读。在镜头中同时保留：
* `narration`：标准英文拼写（供字幕与文档展示），如 `"Every ruler before Li Bing..."`
* `tts_text`：英文语音拼写（仅喂给 Kokoro），如 `"Every ruler before Lee Bing..."`

常用实测对照表：
* `Li Bing` → `Lee Bing`
* `Sichuan` → `Sichwan`
* `Yuzui` → `Yoo-zway`
* `Baopingkou` → `Bow-ping-koh`
* `Dujiangyan` → `Doo-jyang-yen`
* `Qin` → `Chin`

---

## 二、跨 200 张图不崩的“视觉圣经”与多图参考生图法

### 1. 固定画风锚定词（所有母场景与分镜必须统一）
> `Clean 2D flat hand-drawn storybook illustration, 16:9 widescreen, uniform crisp black ink outlines, muted earthy flat cel-shading (warm parchment, slate grey, river teal, ochre clay), matching The Shelter Log YouTube explainer aesthetic. Zero 3D gloss, zero text, zero watermarks.`

### 2. 两阶段出图流程（Anchor-First）
1. **Phase 1 — 锁母场景（每期仅 6–8 张，不含人物）**：
   * 放在 `episodes/<ep_id>/masters/m1_*.jpg` ~ `m8_*.jpg`。
   * 人工花 3 分钟检查确认地标清晰、画风一致。
2. **Phase 2 — 批量多图参考生成分镜（`02_gen_images_api.py`）**：
   * 每次调用同时传入 **`[masters/mX.jpg + assets_shared/character/protagonist_ref.jpg + 单镜动作/天气/昼夜 Prompt]`**。
   * 跑完自动拼出 `out/frames_contact_sheet.jpg`，人工扫一眼把穿帮镜头用 `--shots s08,s14` 定点重刷即可。
3. **无文字原则（Zero AI Text）**：
   * 所有原理图与场景 Prompt 均显式写明 `NO text, NO letters, NO numbers`，全部英文标注交给 `render_overlays.cjs` 程序化叠加，保证 100% 零拼写错字、随时可改字。

---

## 三、从都江堰样片总结的 3 个关键避坑教训

1. **绝不用纯文字灰底/黑底卡片打断视觉连贯性**：
   * 实测发现，从彩色手绘插画突然切到静态灰底文字卡片（尤其持续 6–8 秒）会让观众立刻产生“画面断片/廉价 PPT”感。
   * **正确解法**：原理数据直接在手绘原理图上用 `playwright + Canvas` 做 30fps 动态粒子/高亮演变（参考 `pipeline/render_yuzui_anim.cjs`）；工程数字指标直接叠加在实景推近画面底部（`scene_stats`）。
2. **绝不用数学白噪声合成“持续风雨/江水底噪”**：
   * 宽频白噪声滤波听起来极易像电流沙沙杂音，严重削弱沉稳人声的质感。
   * **正确解法**：人声 100% 绝对主导 + 极低音量纯和声氛围 Pad（约 6%）+ 极少数章节乐器提示音；如需真实自然环境音，必须放真实录制的 CC0 WAV 到 `assets_shared/sfx_library/`。
3. **15 分钟正式长片的切镜密度控制**：
   * 样片为了展示单镜效果，每镜 5.5–8 秒；正式 12–15 分钟长片应把每句拆短，控制在 **平均 3.5–4.5 秒一换图**（每 15 分钟约 180–220 镜），留存率会显著优于长停顿静帧。

---

## 四、常用运维命令速查

```powershell
# 创建新期模板
python pipeline/new_episode.py ep02_ancient_winter --title "..." --year "1100 AD"

# 仅拼装当前 frames 的联系表预览
python pipeline/02_gen_images_api.py episodes/ep01_dujiangyan_pilot --backend contact-sheet-only

# 全流程跑完（含配音 + 混音 + 渲染 + QC）
powershell -ExecutionPolicy Bypass -File .\pipeline\run_episode.ps1 episodes\ep01_dujiangyan_pilot

# 改完动画/叠层/混音后，跳过配音秒级重出成片与质检
powershell -ExecutionPolicy Bypass -File .\pipeline\run_episode.ps1 episodes\ep01_dujiangyan_pilot -SkipTTS

# 单独运行自动化质检并生成 12 格全片抽帧拼图
python pipeline/06_qc_check.py episodes/ep01_dujiangyan_pilot
```
