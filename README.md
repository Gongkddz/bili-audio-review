<p align="center"><img src="docs/cover.svg" alt="音频波形聚焦" width="820"></p>

<h1 align="center">B 站速览</h1>
<p align="center">把视频变成一份能定位原话、能追问的观点笔记。</p>
<p align="center">
  <a href="https://github.com/Gongkddz/bili-audio-review/releases/latest"><strong>下载最新版</strong></a> ·
  <a href="#交给-agent">交给 Agent</a> ·
  <a href="#手动运行">手动运行</a> ·
  <a href="#输出示例">输出示例</a>
</p>
<p align="center">
  <img alt="platforms" src="https://img.shields.io/badge/platforms-Windows%20%7C%20Linux%20%7C%20macOS-4c6ef5">
  <img alt="license" src="https://img.shields.io/badge/license-MIT-2f9e44">
</p>

发一个 B 站链接。BBDown 只取音轨，SenseVoiceSmall 在本机转写，Agent 从原文提炼结论和论据，略过口播广告、寒暄和重复铺垫。看到值得深挖的观点，可以直接追问，再按时间戳回到原视频。

| 你想做什么 | 直接用 |
| --- | --- |
| 让 Agent 帮我看视频 | 把仓库链接和视频链接发给 Agent |
| 自己把视频转成 TXT | 下载对应平台的启动包，解压后运行 `Start.cmd` / `run.sh` |
| 在无法上网的电脑转写已有录音 | 在可联网机器生成离线包，再整包复制 |

## 支持平台

安装器会识别当前系统和架构，只下载 `dependencies.json` 里对应的那一份。

| 平台 | 状态 |
| --- | --- |
| Linux arm64（含 Android PRoot Ubuntu 24.04） | **v2.0.0 已实测**（下载、转写、总结） |
| Windows x64 | 依赖配置齐全；v1.0.0 在 Windows 11 x64 实测，v2.0.0 本轮未复测 |
| Linux x64 | 依赖配置齐全，未实测 |
| macOS arm64 / x64 | 依赖配置齐全，未实测 |
| Windows arm64 | 依赖配置齐全，未实测 |

## 下载即用（Release）

1. 从 [Release](https://github.com/Gongkddz/bili-audio-review/releases/latest) 下载对应平台的 `bili-audio-review-<平台>-bootstrap.zip`，完整解压到可写目录。
2. Windows 双击 `Start.cmd`；Linux / macOS 在终端执行 `bash run.sh`（或 `./run.sh`，首次可能需要 `chmod +x run.sh`）。Linux / macOS 的系统里需要有 `python3`（3.9 及以上）来跑首次安装；Windows 由 `setup.ps1` 用 PowerShell 取回 portable Python。
3. 首次运行从上游下载该平台的 Python 3.12、sherpa-onnx、BBDown、FFmpeg 和 SenseVoice / Silero VAD 模型（约 350–450 MB，视平台而定），逐项核对 SHA-256，装进项目自己的 `runtime/`。失败会中止，重跑即可续传 `.cache/downloads/` 缓存。
4. 在 `output/` 下查看该任务的 `transcript.txt`。在 Android / DSH Go 手机上，如果 `/sdcard/Download/DSH-Go/` 存在，默认写到其 `视频速览/` 子目录。

参数支持视频链接、`b23.tv` 分享链接、BV/av 号和本地音频。长链接用 `?p=2` 指定分 P，也可用 `--page 2` 覆盖。普通链接默认 P1。

## 交给 Agent

把这段发给能够在你的电脑上执行命令的 Agent，再附上要看的视频链接。

> 请在本机部署 https://github.com/Gongkddz/bili-audio-review ，读取仓库的 AGENTS.md 和 bili-audio-review 技能。帮我看下面这个 B 站视频，略过广告和铺垫，按时间戳提炼核心观点，并点评证据能支持什么。

在仓库里开聊，Agent 可直接读取仓库内的技能。要在其他对话中调用，执行下面的命令安装全局技能（会记录当前部署位置）：

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1 -InstallSkill
~~~

~~~bash
python3 setup.py --install-skill
~~~

安装后可用 `$bili-audio-review 帮我看 BV…`。接着问“他最关键的证据在哪？”或“这个结论有什么反例？”即可。

## 手动运行

Windows（PowerShell）：

~~~powershell
.\run.ps1 --url 'https://www.bilibili.com/video/BV1XB4y1A7mK/'
.\run.ps1 --audio 'D:\录音\访谈.m4a' --language zh
~~~

Linux / macOS（bash）：

~~~bash
./run.sh --url 'https://www.bilibili.com/video/BV1XB4y1A7mK/'
./run.sh --audio '/sdcard/Download/录音.m4a' --language zh
~~~

如果本机限制运行未签名脚本，可用 `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run.ps1 --url 'BV号'`。这个参数仅作用于本次 PowerShell 进程。

### 跨平台结构

| 文件 | 作用 |
| --- | --- |
| `review_audio.py` | 核心：链接解析、只下音轨、解码、VAD 分句、SenseVoice 转写 |
| `setup.py` | 唯一安装器：识别平台，按清单下载并校验 SHA-256，原子替换 `runtime/` |
| `dependencies.json` | 平台矩阵：Windows / Linux / macOS 的 x64 与 arm64，各自对应哪套 Python、wheel、BBDown、FFmpeg |
| `run.sh` / `run.ps1` / `Start.cmd` | 启动器；缺依赖时自动调 `setup.py` |
| `setup.ps1` | Windows 上只负责先取回带哈希的 portable Python，其余仍交给 `setup.py` |
| `build-release.py` | 生成各平台启动包和 `SHA256SUMS.txt`；`--offline` 可打当前平台离线包 |
| `skills/` + `AGENTS.md` | 给 Agent 读的技能与仓库约定 |

## 输出示例

**视频**　《一分钟科哲｜科学是真实的，抑或只是有用的工具？》 [原视频](https://www.bilibili.com/video/BV1XB4y1A7mK/)

**一句话观点**　科学理论能解释经验现象，而它描述的实体是否独立存在，仍是一个可以讨论的问题。

| 时间 | 值得回听的内容 |
| --- | --- |
| `00:03` | 作者区分命题为真与对象独立存在，以数学等式引出问题。 |
| `00:51` | 以马赫对原子概念的态度举例，说明理论有解释力与承认实体存在可以分别讨论。 |
| `01:20` | 作者给出实在论占上风的历史判断。短片里的个别例子还不足以证明整个学界的转向。 |

每次转写在输出目录下保存独立音频、带时间戳的 TXT 和来源记录。Agent 补写 `review.md`，追问时可以复用。

## 制作离线包

~~~bash
python build-release.py --offline
~~~

从锁定清单组装当前平台的干净包，生成 `dist/bili-audio-review-<平台>-offline.zip` 和对应的 SHA-256 文件。第一次组装需要联网。整包解压后可离线转写本地音频，下载 B 站音轨仍需要访问 B 站。离线包含第三方二进制，分发前请自行确认 [第三方组件与许可](THIRD_PARTY_NOTICES.md)。

## 第三方组件与许可

**仓库和公开 Release 的启动包只含本项目源码、安装脚本、依赖清单和许可文本，不含第三方二进制或模型。** 首次运行从上游下载并核对 SHA-256。完整清单、版本、用途与许可文本见 [第三方依赖与许可](THIRD_PARTY_NOTICES.md)。

- 原创代码与文档：MIT，见 [LICENSE](LICENSE)。
- BBDown（MIT）、sherpa-onnx（Apache-2.0）、Silero VAD（MIT）、SenseVoiceSmall（FunASR 模型许可）等由各自作者发布。
- FFmpeg 二进制采用 GPL 构建，经 imageio-ffmpeg 分发；SenseVoice INT8 的具体再分发许可仍有待上游澄清。

## 环境与边界

- 首次部署需要联网；转写在本机进行。总结、点评和追问由你使用的 Agent 处理，转写文字会进入该对话。
- 观点笔记基于听到的内容。画面里的图表、字幕和演示动作可能需要回看原视频。人名、术语、数字可能有转写错误。
- BBDown 上游已归档，B 站接口变化可能影响解析。遇到受限视频、找不到独立音轨或下载失败时，可查看任务目录中的 `bbdown.log`，也可直接传本地音频。[BBDown 项目](https://github.com/nilaoda/BBDown)
- 手机端（Android PRoot Ubuntu）非真实虚拟机，依赖使用 portable Python；转写内存占用有限，建议一次只跑一个任务。
- 受限 / 充电专属视频需要登录 Cookie；这需要另带参数，普通公开视频一般可直接解析。

[MIT](LICENSE) · [第三方依赖与许可](THIRD_PARTY_NOTICES.md)
