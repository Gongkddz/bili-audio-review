# B 站速览

用户要求安装或分析视频时，使用 [bili-audio-review](skills/bili-audio-review/SKILL.md)。仓库位置就是部署根目录。全部命令从仓库目录启动，适用于 Windows x64。

1. 用 `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1` 部署到 `runtime\`。脚本校验锁定依赖的 SHA-256，只写项目目录，无需管理员权限。
2. 用 `.\run.ps1 --url '视频链接或 BV 号'` 处理用户给的链接。已有音频时用 `.\run.ps1 --audio '本地文件路径'`。
3. 读取 stdout JSON 中的 `manifest`，从同目录的 `transcript.txt` 找论点、论据和时间戳。按技能指引保存 `review.md`，并给用户结果与转写路径。

用户希望在其他 Codex 对话里也能调用时，执行 `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1 -InstallSkill`。脚本遇到不同内容的同名技能时会保留现有版本。仅在本仓库中运行时直接读取仓库内的技能即可。

`output/`、`runtime/`、`.cache/` 和 `dist/` 是本机数据。提交时保留源码和依赖锁定文件，排除音频、转写、凭证、日志和分发产物。
