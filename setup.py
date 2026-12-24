#!/usr/bin/env python3
"""Install the pinned runtime for B 站速览 on Windows, Linux or macOS.

Run this with any Python 3.9+ (the launchers do it for you). It reads
dependencies.json, picks the assets for the current platform, verifies every
SHA-256, and swaps the result into runtime/ atomically.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import uuid
import zipfile

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / "runtime"
CACHE = ROOT / ".cache"
DOWNLOADS = CACHE / "downloads"
MANIFEST = ROOT / "dependencies.json"
SENSEVOICE_DIR = "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17"
PLATFORMS = ("windows-x64", "windows-arm64", "linux-x64", "linux-arm64", "macos-x64", "macos-arm64")


def is_windows(key):
    return key.startswith("windows")


def site_packages(key):
    return "python/Lib/site-packages" if is_windows(key) else "python/lib/python3.12/site-packages"


def python_path(key):
    return "python/python.exe" if is_windows(key) else "python/bin/python3"


def required_files(key):
    exe = ".exe" if is_windows(key) else ""
    return [
        python_path(key),
        f"{site_packages(key)}/sherpa_onnx/__init__.py",
        f"tools/bbdown/BBDown{exe}",
        f"tools/ffmpeg/bin/ffmpeg{exe}",
        "models/silero_vad.onnx",
        f"models/{SENSEVOICE_DIR}/model.int8.onnx",
        f"models/{SENSEVOICE_DIR}/tokens.txt",
    ]


def licenses_for(key):
    return [
        ("licenses/BBDown.txt", "tools/bbdown/LICENSE"),
        ("licenses/FFmpeg-GPLv3.txt", "tools/ffmpeg/LICENSE"),
        ("licenses/Silero-VAD.txt", "models/Silero-VAD-LICENSE"),
        ("licenses/FunASR-Model.txt", "models/FunASR-MODEL_LICENSE"),
        ("licenses/sherpa-onnx-Apache-2.0.txt", f"{site_packages(key)}/sherpa_onnx/LICENSE"),
    ]


def platform_key():
    machine = platform.machine().lower()
    if sys.platform.startswith("win"):
        if machine in {"arm64", "aarch64"}:
            return "windows-arm64"
        if machine in {"amd64", "x86_64"}:
            return "windows-x64"
    elif sys.platform == "darwin":
        if machine in {"arm64", "aarch64"}:
            return "macos-arm64"
        if machine in {"x86_64", "amd64"}:
            return "macos-x64"
    elif sys.platform.startswith("linux"):
        if machine in {"aarch64", "arm64"}:
            return "linux-arm64"
        if machine in {"x86_64", "amd64"}:
            return "linux-x64"
    raise SystemExit(f"不支持的平台：{sys.platform} / {machine}。支持 Windows、Linux、macOS 的 x64 与 arm64。")


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def manifest():
    try:
        document = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise SystemExit(f"无法读取 dependencies.json：{error}")
    if document.get("schema") != 2:
        raise SystemExit("dependencies.json 的 schema 不是 2。")
    return document


def assets_for(document, key):
    platforms = document.get("platforms", {})
    if key not in platforms:
        raise SystemExit(f"dependencies.json 中没有平台 {key}。可选：{', '.join(sorted(platforms))}")
    assets = list(document.get("models", [])) + list(platforms[key].get("assets", []))
    missing = [asset.get("name") for asset in assets if not asset.get("sha256")]
    if missing:
        raise SystemExit(f"dependencies.json 中缺少 SHA-256：{missing}")
    return assets


def runtime_ready(key, stamp):
    stamp_file = RUNTIME / "manifest.sha256"
    if not stamp_file.is_file():
        return False
    if stamp_file.read_text(encoding="ascii", errors="ignore").strip() != stamp:
        return False
    return all((RUNTIME / name).is_file() for name in required_files(key))


def download(asset):
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    destination = DOWNLOADS / asset["name"]
    if destination.is_file() and sha256_file(destination) == asset["sha256"]:
        return destination
    partial = destination.with_name(destination.name + ".partial")
    print(f"下载 {asset['name']}", flush=True)
    request = urllib.request.Request(asset["url"], headers={"User-Agent": "bili-audio-review-setup"})
    with urllib.request.urlopen(request, timeout=120) as response, partial.open("wb") as output:
        for block in iter(lambda: response.read(1024 * 1024), b""):
            output.write(block)
    actual = sha256_file(partial)
    if actual != asset["sha256"]:
        partial.unlink(missing_ok=True)
        raise SystemExit(f"SHA-256 不匹配：{asset['name']}（得到 {actual}）")
    os.replace(partial, destination)
    return destination


def safe_join(base, relative):
    base = Path(base).resolve()
    target = (base / relative).resolve()
    if target != base and base not in target.parents:
        raise RuntimeError(f"压缩包路径越界：{relative}")
    return target


def relative_member(name, strip):
    parts = name.replace("\\", "/").split("/")
    return "/".join(parts[strip:])


def extract_zip(archive, target, entries, strip):
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as bundle:
        for info in bundle.infolist():
            if info.is_dir():
                continue
            if entries and info.filename not in entries:
                continue
            relative = relative_member(info.filename, strip)
            if not relative:
                continue
            destination = safe_join(target, relative)
            destination.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(info) as source, destination.open("wb") as output:
                shutil.copyfileobj(source, output)


def extract_tar(archive, target, entries, strip):
    target.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, mode="r:*") as bundle:
        for member in bundle.getmembers():
            name = member.name.replace("\\", "/")
            if entries and name not in entries:
                continue
            relative = relative_member(name, strip)
            if not relative:
                continue
            destination = safe_join(target, relative)
            if member.isdir():
                destination.mkdir(parents=True, exist_ok=True)
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            if member.issym():
                if destination.is_symlink() or destination.exists():
                    destination.unlink()
                os.symlink(member.linkname, destination)
                continue
            if member.islnk():
                source = safe_join(target, relative_member(member.linkname, strip))
                if source.is_file():
                    shutil.copyfile(source, destination)
                continue
            if not member.isfile():
                continue
            with bundle.extractfile(member) as source, destination.open("wb") as output:
                shutil.copyfileobj(source, output)
            try:
                destination.chmod(member.mode & 0o777)
            except OSError:
                pass


def extract(asset, stage):
    archive = download(asset)
    if not asset.get("archive", True):
        destination = stage / asset["target"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(archive, destination)
        return
    target = stage / asset["target"]
    entries = asset.get("entries") or []
    strip = int(asset.get("strip", 0))
    name = archive.name.lower()
    if name.endswith((".zip", ".whl")):
        extract_zip(archive, target, entries, strip)
    elif name.endswith((".tar.gz", ".tgz", ".tar.bz2", ".tar.xz")):
        extract_tar(archive, target, entries, strip)
    else:
        raise SystemExit(f"未知的压缩格式：{asset['name']}")
    if asset.get("rename") and entries:
        source = safe_join(target, relative_member(entries[0], strip))
        source.replace(target / asset["rename"])


def mark_executable(stage):
    if os.name == "nt":
        return
    for name in ("tools/bbdown/BBDown", "tools/ffmpeg/bin/ffmpeg",
                 "python/bin/python3", "python/bin/python3.12"):
        path = stage / name
        if path.exists() and not path.is_symlink():
            try:
                path.chmod(path.stat().st_mode | 0o111)
            except OSError:
                pass


def install_licenses(stage, key):
    for source, target in licenses_for(key):
        file = ROOT / source
        if file.is_file():
            destination = stage / target
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, destination)


def verify_install(stage, key):
    for name in required_files(key):
        if not (stage / name).is_file():
            raise SystemExit(f"安装不完整，缺少 {name}")
    result = subprocess.run(
        [str(stage / python_path(key)), "-I", "-B", "-c",
         "import sherpa_onnx; assert sherpa_onnx.__version__ == '2.0.4', sherpa_onnx.__version__"],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise SystemExit("安装的 Python 无法加载 sherpa-onnx：\n" + (result.stderr or result.stdout))


def prepare_stage(document, key, stage, verify):
    stage.mkdir(parents=True, exist_ok=True)
    for asset in assets_for(document, key):
        extract(asset, stage)
    mark_executable(stage)
    install_licenses(stage, key)
    (stage / "manifest.sha256").write_text(sha256_file(MANIFEST) + "\n", encoding="ascii")
    if verify:
        verify_install(stage, key)


def install(document, key, stamp):
    if runtime_ready(key, stamp):
        return
    CACHE.mkdir(parents=True, exist_ok=True)
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    lock_path = CACHE / "setup.lock"
    try:
        lock = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise SystemExit("另一个 setup 正在运行；若上次异常退出，可删除 .cache/setup.lock 后重试。")
    stage = None
    backup = None
    try:
        os.close(lock)
        stage = CACHE / ("stage-" + uuid.uuid4().hex)
        prepare_stage(document, key, stage, verify=True)
        if RUNTIME.exists():
            backup = CACHE / ("runtime-backup-" + uuid.uuid4().hex)
            shutil.move(str(RUNTIME), str(backup))
        try:
            shutil.move(str(stage), str(RUNTIME))
            stage = None
        except OSError:
            if backup is not None:
                shutil.move(str(backup), str(RUNTIME))
                backup = None
            raise
        print(f"运行环境就绪：{RUNTIME}", flush=True)
    finally:
        if stage is not None and stage.exists():
            shutil.rmtree(stage, ignore_errors=True)
        if backup is not None and backup.exists():
            shutil.rmtree(backup, ignore_errors=True)
        lock_path.unlink(missing_ok=True)


def install_skill(destination):
    source = ROOT / "skills" / "bili-audio-review"
    if destination:
        bases = [Path(destination).expanduser()]
    else:
        home = Path.home()
        bases = [home / ".agents" / "skills", home / ".codex" / "skills"]
        if not any(base.is_dir() for base in bases):
            bases = [home / ".agents" / "skills"]
    for base in bases:
        base.mkdir(parents=True, exist_ok=True)
        target = base / "bili-audio-review"
        if target.exists():
            existing = target / "SKILL.md"
            if not existing.is_file() or existing.read_bytes() != (source / "SKILL.md").read_bytes():
                print(f"已存在不同内容的同名技能，保留现有版本：{target}")
                continue
        else:
            shutil.copytree(source, target)
        (target / "install-root.txt").write_text(str(ROOT) + "\n", encoding="utf-8")
        print(f"技能已安装：{target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install-skill", nargs="?", const="", default=None, metavar="DIR",
                        help="把技能安装到 DIR（默认 ~/.agents/skills，或已有的 ~/.codex/skills）")
    parser.add_argument("--platform", choices=PLATFORMS, help="覆盖自动检测的平台（仅用于离线打包）")
    parser.add_argument("--stage-only", nargs="?", const=str(RUNTIME), default=None, metavar="DIR",
                        help="只把运行时准备并校验到 DIR，不替换 runtime/（仅用于离线打包）")
    args = parser.parse_args()

    document = manifest()
    key = args.platform or platform_key()
    stamp = sha256_file(MANIFEST)

    if args.stage_only:
        stage = Path(args.stage_only)
        if stage.exists():
            shutil.rmtree(stage)
        prepare_stage(document, key, stage, verify=(key == platform_key()))
        print(f"运行时已准备：{stage}")
    else:
        install(document, key, stamp)

    if args.install_skill is not None:
        install_skill(args.install_skill or None)


if __name__ == "__main__":
    main()
