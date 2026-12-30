# ai_video 交接文档

交接对象：Antigravity  
项目目录：`D:\work_file\ai_video\ai_video`  
当前样片：`episodes/ep01_dujiangyan_pilot`

## 1. 当前成果

已经用本机 CosyVoice3 完整生成了一版都江堰样片。成片文件如下。

```text
episodes/ep01_dujiangyan_pilot/out/final_cosyvoice.mp4
```

相关文件如下。

```text
episodes/ep01_dujiangyan_pilot/out/cover_cosyvoice_16x9.jpg
episodes/ep01_dujiangyan_pilot/out/cover_cosyvoice_3x4.jpg
episodes/ep01_dujiangyan_pilot/out/qc_cosyvoice_contact_sheet.jpg
```

本版技术结果如下。

- 时长约 109.03 秒
- 分辨率 1280×720
- 30 fps
- H.264 视频和 AAC 44.1 kHz 双声道音频
- 音画时长差 0.016 秒
- 自动 QC 结果为 `PASS`
- 原有 `out/final_pilot.mp4` 没有覆盖

当前片子是原仓库里的 pilot，规划时长约 2 分钟。它不是 8–15 分钟长片，长片需要后续扩写脚本和分镜。

## 2. 已完成的环境和代码工作

### 本机环境复用

- 使用仓库内 `.venv` 运行项目
- 复用已有 Python 3.11.9
- 复用已有 PyTorch 2.11.0+cu128
- RTX 5060 Ti CUDA 可用
- 复用已有 CosyVoice 依赖和模型
- 复用已有 Node.js、Playwright、Three.js 和 FFmpeg

CosyVoice 目录为：

```text
D:\work_doc\open_resource\CosyVoice
```

使用的模型为：

```text
D:\work_doc\open_resource\CosyVoice\pretrained_models\Fun-CosyVoice3-0.5B
```

使用的英文参考音频为：

```text
D:\work_doc\open_resource\CosyVoice\voice-my-women-English.mp3
```

### 修改的文件

#### `pipeline/01_tts_align.py`

增加了 `cosyvoice` TTS 后端，保留 `kokoro` 作为默认后端。

新增能力如下。

- `--tts-backend cosyvoice`
- `--cosyvoice-root`
- `--cosyvoice-model-dir`
- `--cosyvoice-prompt-wav`
- `--cosyvoice-fp32`
- CosyVoice3 模型只加载一次
- 每个镜头分别生成 WAV
- CosyVoice 的 24 kHz 输出自动重采样到项目使用的 44.1 kHz
- 根据真实旁白时长重新生成 `storyboard.json`
- 在 CosyVoice3 文本前补充 `You are a helpful assistant.<|endofprompt|>`
- 将 Numba 临时缓存放到 `.tools/cosyvoice_tmp`

#### `pipeline/run_episode.ps1`

增加了以下参数。

- `-TTSBackend kokoro|cosyvoice`
- `-CosyVoiceRoot`
- `-CosyVoiceModelDir`
- `-CosyVoicePromptWav`
- `-CosyVoiceFP32`

脚本优先使用仓库内 `.venv\Scripts\python.exe`，避免被系统 PATH 中的 Python 3.14 误调用。

#### `README.md`

增加了 CosyVoice3 的运行示例。

#### `.gitignore`

增加了 `.tools/cosyvoice_tmp/`，避免运行缓存进入版本控制。

## 3. 重跑命令

在仓库根目录执行。

```powershell
cd D:\work_file\ai_video\ai_video

$env:PATH = "$PWD\.venv\Scripts;D:\ffmpeg\ffmpeg-8.1.1-full_build-shared\bin;$env:PATH"
$cosy = "D:\work_doc\open_resource\CosyVoice"

powershell -ExecutionPolicy Bypass -File .\pipeline\run_episode.ps1 `
  episodes\ep01_dujiangyan_pilot `
  -TTSBackend cosyvoice `
  -CosyVoiceRoot $cosy `
  -CosyVoiceModelDir "$cosy\pretrained_models\Fun-CosyVoice3-0.5B" `
  -CosyVoicePromptWav "$cosy\voice-my-women-English.mp3" `
  -OutName final_cosyvoice.mp4
```

如果只想重新生成旁白和时间轴，不想继续渲染视频，可以执行。

```powershell
$py = "$PWD\.venv\Scripts\python.exe"
& $py .\pipeline\01_tts_align.py `
  episodes\ep01_dujiangyan_pilot `
  --tts-backend cosyvoice `
  --cosyvoice-root $cosy `
  --cosyvoice-model-dir "$cosy\pretrained_models\Fun-CosyVoice3-0.5B" `
  --cosyvoice-prompt-wav "$cosy\voice-my-women-English.mp3"
```

## 4. 已知缺口：当前成片没有字幕

这是当前最明显的待办事项。

目前项目状态如下。

- `script_plan.json` 和 `storyboard.json` 里有每个镜头的旁白文本和起止时间
- `pipeline/01_tts_align.py` 会写入 `start_sec`、`end_sec`、`start_frame` 和 `end_frame`
- `pipeline/render_overlays.cjs` 只渲染标题、徽章、统计卡和封面
- 没有字幕生成器
- 没有 SRT、VTT 或 ASS 输出
- `pipeline/05_assemble_video.py` 没有字幕叠加步骤

因此当前视频有旁白和图形文字，但没有逐句英文字幕。

## 5. 建议的字幕实现顺序

建议先做英文烧录字幕，同时额外导出一个 `.srt` 文件。这样成片直接可看，也方便后续上传 YouTube 时使用独立字幕轨。

### 建议输入

从以下文件读取。

```text
episodes/ep01_dujiangyan_pilot/storyboard.json
```

每个 `shot` 使用以下字段。

```text
start_sec
end_sec
narration 或 tts_text
```

### 建议输出

```text
episodes/ep01_dujiangyan_pilot/out/final_cosyvoice.srt
episodes/ep01_dujiangyan_pilot/out/final_cosyvoice_subtitled.mp4
```

### 推荐样式

- 英文字幕，白字
- 深色半透明底或黑色描边
- 放在画面底部安全区，避免遮住现有底部统计条
- 每行约 38–48 个英文字符
- 最多两行
- 字幕时间沿用 `start_sec` 和 `end_sec`
- `merged_into_prev` 的镜头仍需使用自己的时间范围显示字幕，视频画面可以继续使用上一镜头的连续动画

### 推荐接入位置

最小改动方案是在 `pipeline/05_assemble_video.py` 完成无字幕 MP4 后，再增加一个字幕后处理步骤。

另一种方案是增加独立脚本，例如：

```text
pipeline/07_subtitles.py
```

由它完成以下工作。

1. 从 `storyboard.json` 生成 SRT
2. 使用 FFmpeg 将 ASS 或 SRT 烧录进视频
3. 输出新的 `final_cosyvoice_subtitled.mp4`
4. 对新文件重新调用 `pipeline/06_qc_check.py`

不要覆盖无字幕原片，保留两个版本便于对比。

## 6. 交接时需要注意的事项

- CosyVoice3 首次加载模型较慢，这是正常现象
- CosyVoice3 推理会占用显存，当前实测可以在 RTX 5060 Ti 上完成
- `--cosyvoice-prompt-wav` 参数名虽然带有 `wav`，当前实现也能读取本机的 MP3 参考音频
- 当前视频使用 `libx264` 编码，Torch/CUDA 主要用于 CosyVoice 推理，编码流程没有改成 NVENC
- `ENV_REPORT_5060Ti.md` 是之前的环境报告
- `episodes/ep01_dujiangyan_pilot/out/smoke_test.mp4` 是之前的渲染冒烟产物
- 工作区当前有未提交修改，包含 CosyVoice 接入代码、README、`.gitignore` 和生成的输出文件

## 7. 验收标准

字幕工作完成后，至少检查以下项目。

- 字幕覆盖全部 13 个镜头
- 字幕不会遮挡标题、徽章和底部统计条
- 旁白和字幕的起止时间基本一致
- `final_cosyvoice_subtitled.mp4` 音画同步误差仍小于 0.35 秒
- 首帧不是纯黑
- 自动 QC 通过
- 原始 `final_cosyvoice.mp4` 仍然存在
