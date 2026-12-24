# B 站速览

用户要求安装或分析视频时，使用 [bili-audio-review](skills/bili-audio-review/SKILL.md)。仓库位置就是部署根目录。

1. Windows 用 `.\run.ps1 --url '视频链接或 BV 号'`；Linux / macOS 用 `./run.sh --url '...'`。已有音频时加 `--audio`。首次运行会自动运行 `setup.py`，按 `dependencies.json` 安装并校验当前平台的依赖。
2. 读 stdout 最后一行的 JSON 取 `manifest`，从同目录的 `transcript.txt` 找论点、论据和时间戳。按技能指引保存 `review.md`，并给用户结果与转写路径。
3. 用户希望在其他 Agent 对话里也能调用时：Windows 执行 `.\setup.ps1 -InstallSkill`，Linux / macOS 执行 `python3 setup.py --install-skill`。遇到不同内容的同名技能时会保留现有版本。

`output/`、`runtime/`、`.cache/`、`.venv/`、`dist/` 是本机数据。提交时只保留源码、启动脚本、锁定清单和许可文本；排除音频、转写、模型、二进制、凭证、日志与分发产物。
