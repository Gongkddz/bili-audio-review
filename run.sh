#!/usr/bin/env bash
# 跨平台入口（Linux / macOS）：./run.sh --url '视频链接或 BV 号'  |  ./run.sh --audio '/path/录音.m4a'
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="$DIR/runtime/python/bin/python3"

if [ -x "$PY" ]; then
  "$PY" -I -B "$DIR/setup.py"
else
  if ! command -v python3 >/dev/null 2>&1; then
    echo "需要 python3（3.9 以上，含 venv/标准库）来初始化依赖。" >&2
    exit 1
  fi
  python3 -I -B "$DIR/setup.py"
fi

exec "$PY" -I -B -X utf8 "$DIR/review_audio.py" "$@"
