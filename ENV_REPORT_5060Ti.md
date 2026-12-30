# RTX 5060 Ti 环境报告

检查日期：2026-12-28  
仓库：D:\work_file\ai_video\ai_video  
分支：main，工作区原有跟踪文件已恢复

## 结论

- 项目依赖和 Node 辅助包已在仓库 .venv / .tools\node_modules 就绪。
- .venv 使用本机已有 D 盘 Python 3.11.9，并通过 .pth 复用 CosyVoice 的 CUDA 包，没有重新安装 PyTorch。
- Torch 已确认 2.11.0+cu128，CUDA 可用，设备为 RTX 5060 Ti。
- ONNX Runtime 已确认有 CUDAExecutionProvider。
- ep01_dujiangyan_pilot 的渲染、合成和 QC 冒烟通过，结果为 PASS。
- setup_env.ps1 的 CLI 检查和依赖步骤已按同等命令完成，脚本最后的 Kokoro 模型下载步骤因当前网络的 GitHub HTTPS 握手重置而未完成，因此真实 TTS 尚未验收。冒烟使用了与 storyboard 等时长的静音音轨并使用 -SkipTTS，因此不能视为真实配音验收。

## 硬件与系统

| 项目 | 检测值 |
|---|---|
| GPU | NVIDIA GeForce RTX 5060 Ti |
| 驱动 | 610.60 |
| Compute Capability | 12.0 |
| 显存 | 8151 MiB，总计 |
| 系统 | Windows 11，Intel i7-14700，32 GB RAM |
| C 盘可用 | 12.41 GB |
| D 盘可用 | 165.38 GB |

C 盘余量较低，项目虚拟环境、模型和缓存继续放在 D 盘。

## 已复用的软件

| 软件 | 版本或位置 | 状态 |
|---|---|---|
| Python | D:\SoftWare\Python3.14\python.exe，3.14.2 | PATH 默认版本，只有 CPU Torch |
| 项目 Python | D:\work_file\ai_video\ai_video\.venv\Scripts\python.exe，3.11.9 | 项目实际使用 |
| PyTorch | 2.11.0+cu128 | torch.cuda.is_available() = True |
| ONNX Runtime | 1.26.0 | TensorRT、CUDA、CPU providers 可见 |
| kokoro-onnx | 0.7.0 | 包已安装，模型文件未下载 |
| NumPy / SciPy | 1.26.4 / 1.17.1 | 复用 CosyVoice 环境 |
| soundfile / Pillow | 0.12.1 / 11.3.0 | 复用 CosyVoice 环境 |
| Node.js / npm | v22.22.2 / 10.9.7 | 已有 |
| .tools Node 包 | playwright-core、three | 已安装 |
| FFmpeg | 8.1.1 full build | h264_nvenc、hevc_nvenc、av1_nvenc 可见 |
| Git | 2.51.1 | D:\SoftWare\Git\cmd\git.exe |
| Edge / Chrome | 已安装 | Playwright 可使用 |
| Blender | 未发现 | 可选项，未安装 |
| CUDA Toolkit / nvcc | 未发现 | 项目使用预编译 cu128，不需要单独 Toolkit |

## 代理与服务

- Clash Verge / mihomo 正在运行
- 代理监听 0.0.0.0:7897
- 另有 0.0.0.0:8000 HTTP 服务
- ComfyUI 8188 当前未监听
- ComfyUI 目录存在于 D:\work_doc\Pixelle\comfyUI
- ComfyUI 的 venv\pyvenv.cfg 仍残留旧用户名路径，直接启动可能失败。自动审查拒绝了修改两个共享应用 venv 配置的操作，因此没有改动它们。项目本身使用仓库 .venv，不依赖 ComfyUI。

## 执行记录

1. 按 requirements.txt 补齐了 kokoro-onnx 及其缺失依赖。
2. 清理了 pip 为 kokoro-onnx 临时放入的本地 CPU onnxruntime 和 NumPy 副本，恢复使用 CosyVoice 的 CUDA Runtime 和 NumPy。
3. 安装了 .tools 中的 playwright-core 和 three。
4. 执行 Kokoro 模型下载。GitHub 原站、脚本备用镜像均出现连接重置或 TLS 握手失败，voices-v1.0.bin 和 kokoro-v1.0.int8.onnx 没有落盘。
5. 运行：
   powershell -ExecutionPolicy Bypass -File .\pipeline\run_episode.ps1 episodes\ep01_dujiangyan_pilot -SkipTTS -OutName smoke_test.mp4
6. QC 结果：
   - 视频 1280x720，30 fps，95.63 秒
   - AAC 44.1 kHz 双声道，95.62 秒
   - 音视频同步差 0.014 秒
   - 封面检查通过
   - VERDICT : PASS

输出文件：episodes\ep01_dujiangyan_pilot\out\smoke_test.mp4

## GPU 使用说明

项目 .venv 中 Torch 和 ONNX Runtime 已具备 CUDA 加速能力。当前仓库的 pipeline\05_assemble_video.py 明确使用 FFmpeg libx264 编码，因此这一步默认是 CPU 编码。FFmpeg 的 NVENC 编码器已经可用，但本次没有修改仓库编码策略。

## 后续恢复真实配音

网络能访问 GitHub release 后，在仓库根目录执行：

powershell
.\.venv\Scripts\python.exe .\pipeline\01_tts_align.py --download-only
$env:ONNX_PROVIDER = "CUDAExecutionProvider"
powershell -ExecutionPolicy Bypass -File .\pipeline\run_episode.ps1 episodes\ep01_dujiangyan_pilot -OutName final_pilot_gpu_tts.mp4

本次没有覆盖仓库原有的 final_pilot.mp4。

