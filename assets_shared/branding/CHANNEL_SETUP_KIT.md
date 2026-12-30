# Bronze & Jade (`@BronzeAndJade`) · YouTube 频道视觉与 Studio 全套配置包

> 所有视觉资产均位于 `assets_shared/branding/`，已严格按 YouTube 官方多端尺寸规格渲染并通过安全区复检，可直接在 YouTube Studio 上传与复制粘贴。

---

## 一、品牌视觉资产清单（YouTube Studio → 自定义 → 个人资料 / 品牌塑造）

| 上传位置 | 本地文件 | 规格 | 实测要点 |
|---|---|---|---|
| **头像（Picture）** | `assets_shared/branding/avatar_800x800.png` | `800×800` PNG | **最终定稿：「青铜回纹斗笠 × 翡翠玉璧」极简微笑火柴人主角头像**（与频道永久主角 `protagonist_single.jpg` 100% 同源，斗笠完整包于青铜金与翡翠双环内零裁切；已在 `avatar_size_qa.png` 验证 280px/112px/48px 白底评论小图清晰亮眼） |
| **横幅（Banner image）** | `assets_shared/branding/banner_2560x1440.jpg` | `2560×1440` JPG（< 0.5 MB） | 全部主视觉（青铜玉笠主角徽章 + `BRONZE & JADE` + 副标 + `@BronzeAndJade`）锁定在官方全设备安全区 `1546×423` 内，手机/平板/电脑/TV 均零裁切（参考 `banner_safezone_preview.jpg`） |
| **视频水印（Video watermark）** | `assets_shared/branding/watermark_150x150.png` | `150×150` 透明 PNG | 青铜玉笠圆形金框主角徽章；建议显示时间选择 **「整个视频 (Entire video)」**，右下角常驻可点击订阅徽章 |

---

## 二、频道名称、Handle 与英文简介（Studio → 自定义 → 基本信息）

- **Name**：`Bronze & Jade`
- **Handle**：`@BronzeAndJade`
- **Description（频道简介 · 640 字符，前 150 字符直击搜索关键词，零 AI 演说腔）**：
```text
Bronze & Jade unpacks the forgotten engineering, everyday survival, and real physics of ancient China—told through hand-drawn illustrated documentaries.

How do you split a raging river without a dam? How did ordinary families survive brutal winters with no coal and no glass? How did ancient builders move grain a thousand miles uphill without engines?

Every episode breaks down primary historical records, physical mechanisms, and practical human ingenuity—step by step, without filler or textbook jargon.

New deep-dive episodes on ancient engineering, survival, and dynasties.
Subscribe to explore how the ancient world actually worked.
```

- **Contact email（商务联系邮箱，可选）**：建议单独准备一个干净邮箱（如 `bronzeandjade.contact@gmail.com`）填在频道公开联系栏，不要直接暴露登录主邮箱。

---

## 三、频道设置（YouTube Studio → 设置 Settings）

### 1. 常规（General）
- **默认币种**：`USD - US Dollar`

### 2. 频道 → 基本信息（Channel → Basic info）
- **居住国家/地区（Country of residence）**：按实际情况选择，或选 `United States`（不影响英文内容面向全球英语受众的推荐，但将来绑 AdSense 时税务信息须如实填写）。
- **频道关键词（Keywords，逗号分隔直接粘贴）**：
```text
ancient engineering, ancient history, ancient china, historical documentary, ancient survival, forgotten technology, engineering history, chinese history, ancient architecture, hydraulic engineering, ancient inventions, history explainer, how ancient people lived, illustrated history, Bronze and Jade
```

### 3. 频道 → 高级设置（Channel → Advanced settings）
- **观众群（Audience）**：**务必勾选 `不，将此频道设置为非面向儿童 (No, set this channel as not made for kids)`**！（否则会关闭评论区、关闭个性化广告，RPM 暴跌 80%！）
- **自动生成的字幕**：保持不勾选禁用即可（我们每期均提供高质量外挂 `.srt`）。
- **剪辑片段（Clips）**：勾选允许观众剪辑你的内容（有助于 Shorts / 社区二次传播）。

### 4. 频道 → 功能使用资格（Channel → Feature eligibility）★ 最关键！
- **1. 标准功能（Standard features）**：默认已启用。
- **2. 中级功能（Intermediate features）**：**立刻用手机号短信验证解锁！**
  - 解锁后才能上传 **超过 15 分钟的长视频**（都江堰完整版为 17:49）和 **自定义 16:9 封面**！
- **3. 高级功能（Advanced features）**：新号可通过“建立频道历史记录（约 1–2 个月正常更新）”自动解锁，或用视频/身份证件验证加速（解锁每日更多上传额度、简介外链与 Content ID 申诉资格）。

### 5. 上传默认设置（Upload defaults）
- **基本信息（Basic info）**：
  - **可见性（Visibility）**：默认设 **`不公开 (Unlisted)`**（强烈推荐！每次上传后先在 Studio 里核对清晰度、章节时间戳、字幕和版权检查无误，再手动/定时切 `Public`）。
  - **默认简介页脚（Description）**：
    ```text
    🔔 Subscribe to Bronze & Jade (@BronzeAndJade) for illustrated deep-dives into ancient engineering, everyday survival, and forgotten history.

    #AncientEngineering #AncientHistory #Documentary #BronzeAndJade
    ```
  - **默认标签（Tags）**：`Ancient Engineering,Ancient History,Historical Documentary,Ancient China,Ancient Technology,Bronze and Jade`
- **高级设置（Advanced settings）**：
  - **许可**：标准 YouTube 许可（Standard YouTube License）
  - **类别（Category）**：**`教育 (Education)`**（高 RPM 科普/历史纪录片主力分区，优于 Entertainment）
  - **视频语言**：`英语（美国） / English (United States)`
  - **标题和说明语言**：`英语（美国） / English (United States)`
  - **字幕认证**：`无 (None)`
  - **评论**：开启（`基础审核` 或 `开启`）
  - **AI / 合成内容声明（Altered content）**：我们的 2D 扁平火柴人绘本风格不属于“逼真写实误导性深度伪造（realistic altered/synthetic content）”，按 YouTube 官方说明，**风格化卡通/插画与科普旁白通常无需勾选“逼真合成内容”披露**（仅当画面出现以假乱真的写实人物或虚构现实事件时必须勾选）。

---

## 四、首页布局与首发 3 个播放列表（自定义 → 首页标签页）

建议发第一条长片前先建好 **3 个核心系列播放列表**（即使先空着，发片时直接归类，频道主页立刻显专业）：
1. **`Ancient Engineering Marvels`** — *Damless rivers, earthquake-proof bridges, and gravity-powered machines built centuries before modern steel.*（都江堰 EP01 放入此列表）
2. **`Ancient Survival Guides`** — *How ordinary people and frontier soldiers survived extreme winters, sieges, and daily life in the ancient world.*
3. **`Dynasties & Empires`** — *The hidden systems, logistics, and turning points behind the rise and fall of ancient empires.*

首页分区排序推荐：`为您推荐 (For you)` → `视频 (Videos)` → `Shorts` → `热门播放列表`。

---

## 五、接通本地 `sau` 自动化上传（别名：`BronzeAndJade`）

待你完成上述手动配置且新号正常浏览养号 1–2 天后，如需接通命令行一键上传（需开启本地代理 `127.0.0.1:7897`）：

```powershell
cd D:\work_doc\CapCutDemo\YouTubeVideo\social-auto-upload
sau youtube login --account BronzeAndJade
```
登录成功后会生成独立凭证 `cookies/youtube_BronzeAndJade.json`，与科技号 `FrontierTechExplainer` 彻底隔离。
