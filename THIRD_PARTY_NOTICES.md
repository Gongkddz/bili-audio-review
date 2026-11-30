# 第三方依赖

项目的 MIT 许可证适用于原创代码与文档。首次部署按 [锁定清单](dependencies.json) 从上游下载以下依赖，并核对 SHA-256。上游包内许可随本机完整便携包保留。

| 依赖 | 用途与许可 |
| --- | --- |
| [BBDown 1.6.3](https://github.com/nilaoda/BBDown/tree/1.6.3) | nilaoda · 独立音轨解析与下载 · [MIT](licenses/BBDown.txt) |
| [CPython 3.12.16](https://github.com/python/cpython/tree/v3.12.16) / [Astral Python Build Standalone](https://github.com/astral-sh/python-build-standalone/releases/tag/20261124) | 项目目录内的 Python · PSF License 与构建中第三方组件的条款，见 Python 发行包内许可 |
| [FFmpeg 9.1 Windows Essentials](https://github.com/GyanD/codexffmpeg/releases/tag/9.1) | Gyan Doshi 的 FFmpeg 构建 · 音频检查及解码 · 构建所附 GPL 条款 · [上游源码](https://github.com/FFmpeg/FFmpeg/tree/n9.1) |
| [sherpa-onnx 2.0.3](https://github.com/k2-fsa/sherpa-onnx) | k2-fsa/Xiaomi 及贡献者 · 本地推理 · Apache-2.0，传递依赖条款见 wheel 内的版权和许可文件 |
| [Silero VAD](https://github.com/snakers4/silero-vad) | Silero Team · 语音活动检测 · [MIT](licenses/Silero-VAD.txt) |
| [SenseVoiceSmall](https://github.com/QwenAudio/SenseVoice) · [sherpa-onnx INT8 转换产物](https://github.com/k2-fsa/sherpa-onnx/releases/tag/asr-models) | FunAudioLLM / Alibaba Group 的模型，k2-fsa 转换 · 保留模型名称、上游声明与 [FunASR 模型许可文本](licenses/FunASR-Model.txt) |

公开发行的启动包只含项目源码、安装脚本、依赖清单和所附许可文本。第三方二进制与权重由上游提供，完整便携包供用户本机组装。SenseVoice INT8 的具体再分发许可仍有待上游澄清。 [许可讨论](https://github.com/modelscope/FunASR/issues/3715)
