"""Download a Bilibili audio track and transcribe speech locally on Windows."""

import argparse
from array import array
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / "runtime"
MODELS = RUNTIME / "models"
SENSEVOICE = MODELS / "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17"
VAD = MODELS / "silero_vad.onnx"
BB_DOWN = RUNTIME / "tools" / "bbdown" / "BBDown.exe"
FFMPEG = RUNTIME / "tools" / "ffmpeg" / "bin"
RATE = 16000
VIDEO_ID = re.compile(r"(?:BV[0-9A-Za-z]{10}|av[0-9]+)")
AUDIO_NAME = re.compile(r"P([0-9]+)_([0-9]+)\.(?:m4a|aac|flac|mp4)", re.IGNORECASE)


def video_source(value):
    if VIDEO_ID.fullmatch(value):
        return f"https://www.bilibili.com/video/{value}/", None, value
    url = urlsplit(value)
    if url.scheme not in {"http", "https"} or url.username or url.password:
        raise ValueError("请传入 B 站视频链接、b23.tv 分享链接或 BV/av 号。")
    if url.netloc.lower() in {"www.bilibili.com", "m.bilibili.com", "bilibili.com"}:
        video_id = url.path.removeprefix("/video/").rstrip("/")
        if url.path.startswith("/video/") and VIDEO_ID.fullmatch(video_id):
            raw_page = parse_qs(url.query).get("p", [None])[0]
            page = int(raw_page) if raw_page is not None else None
            if page is not None and page < 1:
                raise ValueError("链接中的分 P 必须是正整数。")
            return f"https://www.bilibili.com/video/{video_id}/", page, video_id
    if url.netloc.lower() == "b23.tv" and re.fullmatch(r"/[0-9A-Za-z]+/?", url.path):
        return f"https://b23.tv{url.path}", None, "b23-" + url.path.strip("/")
    raise ValueError("请传入 B 站视频链接、b23.tv 分享链接或 BV/av 号。")


def download_audio(source, page, folder, ffmpeg, ffprobe):
    log_file = folder / "bbdown.log"
    pattern = "P<pageNumberWithZero>_<cid>"
    command = [str(BB_DOWN), source, "--audio-only", "--skip-cover", "--skip-subtitle",
               "--force-http", "false", "--select-page", str(page), "--work-dir", str(folder),
               "--ffmpeg-path", ffmpeg, "--file-pattern", pattern, "--multi-file-pattern", pattern]
    # BBDown 1.6.3 can fetch full FLV clips even with --audio-only when no DASH track exists.
    info = subprocess.run(command + ["--only-show-info"], cwd=folder, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding="utf-8", errors="replace")
    selected_page = re.search(rf"\] - 开始解析P{page}:", info.stdout)
    available_track = re.search(r"\] - 共计[1-9][0-9]*条音频流[.。]$", info.stdout, re.M)
    if info.returncode or not selected_page or not available_track:
        log_file.write_text(re.sub(r"https?://\S+", "[URL]", info.stdout), encoding="utf-8")
        raise RuntimeError(f"P{page} 未找到独立音频流。诊断日志位于 {log_file}")
    with log_file.open("wb") as log:
        result = subprocess.run(
            command + ["--hide-streams"],
            cwd=folder, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
        )
    files = [(path, AUDIO_NAME.fullmatch(path.name)) for path in folder.iterdir() if path.is_file()]
    matches = [path for path, match in files if match and int(match[1]) == page]
    if result.returncode or len(matches) != 1:
        raise RuntimeError(f"BBDown 未产出指定的 P{page} 音频。诊断日志位于 {log_file}")
    audio = matches[0]
    streams = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "stream=codec_type",
         "-of", "csv=p=0", str(audio)],
        capture_output=True, text=True, check=True,
    ).stdout.split()
    if not streams or set(streams) != {"audio"}:
        raise RuntimeError(f"BBDown 的输出未通过纯音轨检查。诊断日志位于 {log_file}")
    title_match = re.search(r"视频标题[:：]\s*(.+)", log_file.read_text(encoding="utf-8", errors="replace"))
    return audio, title_match[1].strip() if title_match else None


def timecode(seconds):
    hours, rest = divmod(int(seconds * 1000), 3600000)
    minutes, rest = divmod(rest, 60000)
    whole, millis = divmod(rest, 1000)
    return f"{hours:02}:{minutes:02}:{whole:02}.{millis:03}"


def transcribe(audio, folder, ffmpeg, language, threads):
    import sherpa_onnx

    recognizer = sherpa_onnx.OfflineRecognizer.from_sense_voice(
        model=str(SENSEVOICE / "model.int8.onnx"), tokens=str(SENSEVOICE / "tokens.txt"),
        language=language, use_itn=True, num_threads=threads,
    )
    config = sherpa_onnx.VadModelConfig()
    config.sample_rate = RATE
    config.silero_vad.model = str(VAD)
    config.silero_vad.min_silence_duration = 0.24
    config.silero_vad.max_speech_duration = 20
    vad = sherpa_onnx.VoiceActivityDetector(config, buffer_size_in_seconds=60)
    window_size = config.silero_vad.window_size
    block_samples = window_size * 8
    max_blocks = 24 * RATE // block_samples

    def drain():
        while not vad.empty():
            segment = vad.front
            samples = segment.samples
            stream = recognizer.create_stream()
            stream.accept_waveform(RATE, samples)
            recognizer.decode_stream(stream)
            recognized = " ".join(stream.result.text.split())
            if recognized:
                start = segment.start / RATE
                end = (segment.start + len(samples)) / RATE
                yield f"[{timecode(start)}–{timecode(end)}] {recognized}"
            vad.pop()

    transcript = folder / "transcript.txt"
    partial = folder / "transcript.partial"
    ffmpeg_log = folder / "ffmpeg.log"
    count = 0
    with partial.open("w", encoding="utf-8") as output, ffmpeg_log.open("wb") as log:
        command = [ffmpeg, "-nostdin", "-v", "error", "-i", str(audio), "-map", "0:a:0",
                   "-ac", "1", "-ar", str(RATE), "-f", "f32le", "pipe:1"]
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=log) as decoder:
            try:
                blocks = iter(lambda: decoder.stdout.read(4 * block_samples), b"")
                for block_index, block in enumerate(blocks, start=1):
                    samples = array("f")
                    samples.frombytes(block)
                    samples.extend([0.0] * (-len(samples) % window_size))
                    vad.accept_waveform(samples)
                    # The VAD duration setting only changes its detection threshold.
                    # Bound uninterrupted speech so the text stays easy to navigate.
                    if block_index % max_blocks == 0:
                        vad.flush()
                    for line in drain():
                        output.write(line + "\n")
                        count += 1
                if decoder.wait():
                    raise RuntimeError(f"FFmpeg 解码失败。诊断日志位于 {ffmpeg_log}")
                vad.flush()
                for line in drain():
                    output.write(line + "\n")
                    count += 1
            finally:
                if decoder.poll() is None:
                    decoder.kill()
    partial.replace(transcript)
    return count


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("请输入正整数。")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--url", help="Bilibili 视频链接、b23.tv 分享链接或 BV/av 号")
    inputs.add_argument("--audio", type=Path, help="已有的本地音频，用于离线转写")
    parser.add_argument("--page", type=positive_int, help="覆盖链接中的分 P，普通链接默认 P1")
    parser.add_argument("--language", choices=["auto", "zh", "yue", "en", "ja", "ko"], default="auto")
    parser.add_argument("--threads", type=positive_int, default=min(4, os.cpu_count() or 1))
    parser.add_argument("--output", type=Path, default=ROOT / "output")
    args = parser.parse_args()
    if args.page and not args.url:
        parser.error("--page 须与 --url 一起使用。")

    ffmpeg = FFMPEG / "ffmpeg.exe"
    ffprobe = FFMPEG / "ffprobe.exe"
    for path in (ffmpeg, ffprobe, SENSEVOICE / "model.int8.onnx", SENSEVOICE / "tokens.txt", VAD):
        if not path.is_file():
            raise FileNotFoundError(f"缺少部署文件 {path}，请运行 setup.ps1。")

    if args.url:
        if not BB_DOWN.is_file():
            raise FileNotFoundError(BB_DOWN)
        source, linked_page, label = video_source(args.url)
        page = args.page or linked_page or 1
    else:
        audio = args.audio.resolve(strict=True)
        if not audio.is_file():
            raise ValueError("请提供本地音频文件。")
        source, page, label = None, None, "local-audio"

    args.output.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix=f"{label}-", dir=args.output.resolve()))
    print(f"任务目录 {folder}", file=sys.stderr, flush=True)
    title = None
    if args.url:
        audio, title = download_audio(source, page, folder, ffmpeg, ffprobe)
        print(f"已下载 P{page} 纯音频，开始本地转写", file=sys.stderr, flush=True)
    count = transcribe(audio, folder, ffmpeg, args.language, args.threads)
    metadata = {
        "source": source, "title": title, "page": page, "audio": str(audio),
        "transcript": "transcript.txt", "segments": count, "language": args.language,
        "engine": "sherpa-onnx / SenseVoiceSmall INT8 + Silero VAD",
    }
    manifest = folder / "source.json"
    temporary = folder / "source.json.tmp"
    temporary.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(manifest)
    print(json.dumps({"manifest": str(manifest), **metadata}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        sys.exit(f"处理失败。{error}")
