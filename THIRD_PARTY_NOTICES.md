# 第三方依赖与许可

项目的 MIT 许可证只覆盖原创代码与文档。

**仓库和公开 Release 的启动包不包含第三方二进制或模型权重。** 首次运行时 `setup.py` 按 [dependencies.json](dependencies.json) 从上游下载，并逐项核对 SHA-256。下表列出实际使用的第三方组件、用途、许可和随附许可文本。

| 组件 | 作者 / 来源 | 用途 | 许可 |
| --- | --- | --- | --- |
| [BBDown 1.6.3](https://github.com/nilaoda/BBDown/tree/1.6.3) | nilaoda | 独立音轨解析与下载 | [MIT](licenses/BBDown.txt) |
| [CPython 3.12.16](https://github.com/python/cpython/tree/v3.12.16) / [Astral Python Build Standalone 20261124](https://github.com/astral-sh/python-build-standalone/releases/tag/20261124) | Python Software Foundation；Astral 构建 | 项目目录内的 Python 运行时 | PSF License 2.0，[文本](licenses/PSF-LICENSE.txt)；构建所含第三方组件见发行包内许可 |
| [FFmpeg](https://ffmpeg.org/)（9.0.x 各平台构建） | 经 [imageio-ffmpeg 0.8.2](https://github.com/imageio/imageio-ffmpeg) 分发的 BtbN FFmpeg-Builds、GyanD codexffmpeg、evermeet.cx、osxexperts 构建 | 音频解码与纯音轨检查 | GPLv3，[文本](licenses/FFmpeg-GPLv3.txt)；[上游源码](https://github.com/FFmpeg/FFmpeg) |
| [imageio-ffmpeg 0.8.2](https://github.com/imageio/imageio-ffmpeg) | imageio 团队 | FFmpeg 二进制的分发载体（只提取 `ffmpeg` 可执行文件） | [BSD-2-Clause](licenses/imageio-ffmpeg.txt) |
| [sherpa-onnx 2.0.4 / sherpa-onnx-core 2.0.4](https://github.com/k2-fsa/sherpa-onnx) | k2-fsa、Xiaomi 及贡献者 | 本机推理运行时 | [Apache-2.0](licenses/sherpa-onnx-Apache-2.0.txt)（wheel 内附版权与第三方许可文件） |
| [Silero VAD](https://github.com/snakers4/silero-vad) | Silero Team | 语音活动检测 | [MIT](licenses/Silero-VAD.txt) |
| [SenseVoiceSmall](https://github.com/QwenAudio/SenseVoice) · [sherpa-onnx INT8 转换产物](https://github.com/k2-fsa/sherpa-onnx/releases/tag/asr-models) | FunAudioLLM / Alibaba Group；k2-fsa 转换 | 语音识别模型 | 保留模型名称、上游声明与 [FunASR 模型许可文本](licenses/FunASR-Model.txt)；具体再分发许可仍有待上游澄清（[讨论](https://github.com/modelscope/FunASR/issues/3715)） |

## 说明

- 各平台二进制来自上游发布，本项目不修改它们，也不对第三方组件提供任何担保。
- FFmpeg 二进制采用 GPL 构建；`setup.py` 只按清单下载，不在仓库内重新分发。若自行制作离线包并分发，请自行确认 GPL 与模型许可的合规义务。
- 模型与二进制的版权归各自作者所有；本项目按上游许可文本保留署名与声明。
