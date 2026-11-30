<p align="center"><img src="docs/cover.svg" alt="音频波形聚焦" width="820"></p>

<h1 align="center">B 站速览</h1>
<p align="center">把视频变成一份能定位原话、能追问的观点笔记。</p>
<p align="center">
  <a href="https://github.com/Gongkddz/bili-audio-review/releases/latest"><strong>下载 Windows 版</strong></a> ·
  <a href="#交给-agent">交给 Agent</a> ·
  <a href="#手动运行">手动运行</a> ·
  <a href="#输出示例">输出示例</a>
</p>

发一个 B 站链接。BBDown 只取音轨，SenseVoiceSmall 在本机转写，Agent 从原文提炼结论和论据，略过口播广告、寒暄和重复铺垫。看到值得深挖的观点，可以直接追问，再按时间戳回到原视频。

| 你想做什么 | 直接用 |
| --- | --- |
| 让 Codex 帮我看视频 | 把仓库链接和视频链接发给 Agent |
| 自己把视频转成 TXT | 下载便携启动包，解压后双击 `Start.cmd` |
| 在无法上网的电脑转写已有录音 | 在可联网机器生成完整便携包，再整包复制 |

## 交给 Agent

把这段发给**能够在你的 Windows 电脑上执行命令**的 Codex 或其他编码 Agent，再附上要看的视频链接。

> 请在本机部署 https://github.com/Gongkddz/bili-audio-review ，读取仓库的 AGENTS.md 和 bili-audio-review 技能。帮我看下面这个 B 站视频，略过广告和铺垫，按时间戳提炼核心观点，并点评证据能支持什么。

在仓库里开聊，Agent 可直接读取仓库内的技能。要在其他 Codex 对话中调用，运行下面的命令。全局技能会记录当前部署位置，移动项目后可再执行一次更新位置。

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1 -InstallSkill
~~~

安装后可用 `$bili-audio-review 帮我看 BV…`。接着问“他最关键的证据在哪？”或“这个结论有什么反例？”即可。

## 手动运行

1. 从 Release 下载 `bili-audio-review-windows-x64-bootstrap.zip`，完整解压到可写目录。 [下载页](https://github.com/Gongkddz/bili-audio-review/releases/latest)
2. 双击 `Start.cmd`，粘贴链接或 BV 号。首次启动从原项目下载约 310 MB 的依赖，并校验 SHA-256。依赖留在项目目录，无需管理员权限、自备 Python、FFmpeg 或 GPU。
3. 在 `output\` 下查看该任务的 `transcript.txt`。将 TXT 交给常用 AI 助手，配上“用时间戳定位作者的核心结论、论据和证据缺口”的提示即可继续追问。

在 PowerShell 中，参数支持视频链接、`b23.tv` 分享链接、BV/av 号和本地音频。长链接使用 `?p=2` 指定分 P，也能用 `--page 2` 覆盖。普通链接默认 P1。

~~~powershell
.\run.ps1 --url 'https://www.bilibili.com/video/BV1XB4y1A7mK/'
.\run.ps1 --audio 'D:\录音\访谈.m4a' --language zh
~~~

如果本机限制运行未签名脚本，可用 `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run.ps1 --url 'BV号'`。这个参数仅作用于本次 PowerShell 进程。

### 制作完整便携包

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\build-portable.ps1
~~~

脚本从锁定清单组装干净的包，生成 `dist\bili-audio-review-windows-x64-offline.zip` 和对应的 SHA-256 文件。第一次组装需要联网。整包解压后可离线转写本地音频，下载 B 站音轨仍需要访问 B 站。公共 Release 提供首次联网部署的启动包，模型和第三方二进制由上游直接提供。 [第三方依赖与许可](THIRD_PARTY_NOTICES.md)

## 输出示例

**视频**　《一分钟科哲｜科学是真实的，抑或只是有用的工具？》 [原视频](https://www.bilibili.com/video/BV1XB4y1A7mK/)

**一句话观点**　科学理论能解释经验现象，而它描述的实体是否独立存在，仍是一个可以讨论的问题。

| 时间 | 值得回听的内容 |
| --- | --- |
| `00:03` | 作者区分命题为真与对象独立存在，以数学等式引出问题。 |
| `00:51` | 以马赫对原子概念的态度举例，说明理论有解释力与承认实体存在可以分别讨论。 |
| `01:20` | 作者给出实在论占上风的历史判断。短片里的个别例子还不足以证明整个学界的转向。 |

每次转写在 `output/` 下保存独立音频、带时间戳的 TXT 和来源记录。Agent 补写 `review.md`，追问时可以复用。

## 环境与边界

- 面向 Windows x64。在 Windows 11 x64 验证，使用系统 PowerShell、`curl.exe` 和 `tar.exe`。
- 音频转写在本机进行。总结、点评和追问由你使用的 Agent 处理，转写文字会进入该对话。
- 观点笔记基于听到的内容。画面里的图表、字幕和演示动作可能需要回看原视频。人名、术语、数字可能有转写错误。
- BBDown 上游已归档，B 站接口变化可能影响解析。遇到受限视频、找不到独立音轨或下载失败时，可查看任务目录中的 `bbdown.log`，也可直接传本地音频。 [BBDown 项目](https://github.com/nilaoda/BBDown)

原创代码采用 MIT。第三方组件及模型适用各自许可。 [MIT](LICENSE) · [第三方依赖与许可](THIRD_PARTY_NOTICES.md)
