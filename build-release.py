#!/usr/bin/env python3
"""Build release archives for B 站速览.

Bootstrap zips contain only this project's own files (code, launchers, pinned
manifest, licenses); third-party binaries and models are fetched from upstream
on first run and verified against the SHA-256 values in dependencies.json.

Usage:
  python build-release.py                 # all platforms, bootstrap zips
  python build-release.py --platform linux-arm64
  python build-release.py --offline       # current platform, include runtime/
"""

import argparse
import hashlib
from pathlib import Path
import platform
import shutil
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
PLATFORMS = ("windows-x64", "windows-arm64", "linux-x64", "linux-arm64", "macos-x64", "macos-arm64")
EXCLUDED_ROOTS = {".git", ".cache", ".venv", "runtime", "output", "dist", "__pycache__"}


def current_platform():
    machine = platform.machine().lower()
    if sys.platform.startswith("win"):
        return "windows-arm64" if machine in {"arm64", "aarch64"} else "windows-x64"
    if sys.platform == "darwin":
        return "macos-arm64" if machine in {"arm64", "aarch64"} else "macos-x64"
    return "linux-arm64" if machine in {"aarch64", "arm64"} else "linux-x64"


def project_files():
    files = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT)
        if relative.parts[0] in EXCLUDED_ROOTS:
            continue
        if any(part == "__pycache__" for part in relative.parts):
            continue
        if path.name == "install-root.txt" or path.suffix in {".pyc", ".log", ".data"}:
            continue
        files.append(relative)
    return files


def zip_add(archive, path, arcname, executable=False):
    info = zipfile.ZipInfo(str(arcname))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (0o755 if executable or str(arcname).endswith(".sh") else 0o644) << 16
    archive.writestr(info, path.read_bytes())


def build(platform, offline, output):
    variant = "offline" if offline else "bootstrap"
    bundle = output / f"bili-audio-review-{platform}-{variant}.zip"
    temporary = output / (".partial-" + bundle.name)
    with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for relative in project_files():
            zip_add(archive, ROOT / relative, relative)
        if offline:
            runtime = ROOT / "runtime"
            if platform != current_platform() or not (runtime / "manifest.sha256").is_file():
                raise SystemExit("--offline 只支持当前平台，且需先运行 setup.py")
            for path in sorted(runtime.rglob("*")):
                if path.is_file():
                    executable = bool(path.stat().st_mode & 0o111)
                    zip_add(archive, path, Path("runtime") / path.relative_to(runtime), executable)
    temporary.replace(bundle)
    digest = hashlib.sha256(bundle.read_bytes()).hexdigest()
    bundle.with_suffix(bundle.suffix + ".sha256").write_text(f"{digest}  {bundle.name}\n", encoding="ascii")
    print(f"Built: {bundle} ({bundle.stat().st_size / 1024 / 1024:.2f} MB)")
    return bundle, digest


def write_sums(entries, output):
    lines = [f"{digest}  {bundle.name}" for bundle, digest in entries]
    (output / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform", action="append", choices=PLATFORMS,
                        help="平台（可重复；默认全部六个）")
    parser.add_argument("--offline", action="store_true", help="把当前平台的 runtime/ 一起打包（离线包）")
    parser.add_argument("--output", default=str(ROOT / "dist"))
    args = parser.parse_args()

    output = Path(args.output).resolve()
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    platforms = args.platform or (PLATFORMS if not args.offline else [current_platform()])
    entries = []
    for platform in platforms:
        entries.append(build(platform, args.offline, output))
    write_sums(entries, output)


if __name__ == "__main__":
    main()
