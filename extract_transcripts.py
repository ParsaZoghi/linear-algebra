"""Phase 1: local transcript extraction for source/video/*.mp4.

For each video (ordered by its leading lesson number):
  1. Probe for an embedded subtitle stream (ffprobe if on PATH, else PyAV,
     which bundles the FFmpeg libraries).
     If present, extract it (ffmpeg if on PATH, else PyAV decode) as text.
  2. Otherwise transcribe locally with faster-whisper (CUDA float16 if available,
     else CPU int8).
  3. Clean: strip timestamps / VTT-SRT cue numbers / tags, drop consecutive
     duplicate lines.
Writes transcripts/NN_<title>.txt and transcripts/manifest.json.
Already-written transcripts are skipped, so the script is safe to re-run.
Usage: python extract_transcripts.py [base.en|small.en]
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VIDEO_DIR = ROOT / "source" / "video"
OUT_DIR = ROOT / "transcripts"
MODEL_NAME = sys.argv[1] if len(sys.argv) > 1 else "base.en"

TIMESTAMP_RE = re.compile(
    r"^\s*\d{1,2}:\d{2}(:\d{2})?([.,]\d{1,3})?\s*-->\s*\d{1,2}:\d{2}(:\d{2})?([.,]\d{1,3})?.*$"
)
TAG_RE = re.compile(r"<[^>]+>|\{\\[^}]*\}")


def lesson_number(p: Path) -> int:
    m = re.match(r"\s*(\d+)", p.name)
    return int(m.group(1)) if m else 10**6


def slug_title(p: Path) -> str:
    stem = re.sub(r"^\s*\d+\.\s*-?", "", p.stem)          # drop "21. -" prefix
    stem = stem.replace("_", " ").replace("-", " ")
    stem = re.sub(r"[^A-Za-z0-9 ]+", " ", stem)
    return "_".join(stem.split()) or "untitled"


def clean_lines(raw_lines: list[str]) -> str:
    out: list[str] = []
    for line in raw_lines:
        s = line.strip()
        if not s or s == "WEBVTT" or s.isdigit() or TIMESTAMP_RE.match(s):
            continue
        if s.startswith(("NOTE", "STYLE", "Kind:", "Language:")):
            continue
        s = TAG_RE.sub("", s).strip()
        if s and (not out or out[-1] != s):
            out.append(s)
    return "\n".join(out)


def subtitle_stream_index(video: Path) -> int | None:
    if shutil.which("ffprobe"):
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "s",
             "-show_entries", "stream=index", "-of", "csv=p=0", str(video)],
            capture_output=True, text=True,
        )
        idx = [int(x) for x in r.stdout.split() if x.strip().isdigit()]
        return idx[0] if idx else None
    import av
    with av.open(str(video)) as c:
        subs = [s for s in c.streams if s.type == "subtitle"]
        return subs[0].index if subs else None


def extract_subtitles(video: Path, index: int) -> list[str]:
    if shutil.which("ffmpeg"):
        r = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(video), "-map", f"0:{index}", "-f", "srt", "-"],
            capture_output=True, text=True, check=True,
        )
        return r.stdout.splitlines()
    import av
    lines: list[str] = []
    with av.open(str(video)) as c:
        stream = c.streams[index]
        for packet in c.demux(stream):
            for sub in packet.decode():
                for rect in getattr(sub, "rects", []):
                    text = getattr(rect, "text", None) or getattr(rect, "ass", b"")
                    if isinstance(text, bytes):
                        text = text.decode("utf-8", "ignore")
                    if text.count(",") >= 8:          # ASS dialogue line: text is field 9
                        text = text.split(",", 8)[-1]
                    lines.extend(text.replace("\\N", "\n").splitlines())
    return lines


_model = None


def whisper_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        try:
            import ctranslate2
            has_cuda = ctranslate2.get_cuda_device_count() > 0
        except Exception:
            has_cuda = False
        device, compute = ("cuda", "float16") if has_cuda else ("cpu", "int8")
        print(f"[whisper] loading {MODEL_NAME} on {device}/{compute}", flush=True)
        _model = WhisperModel(MODEL_NAME, device=device, compute_type=compute)
    return _model


def transcribe(video: Path) -> list[str]:
    segments, _ = whisper_model().transcribe(
        str(video), language="en", beam_size=1, vad_filter=True,
        condition_on_previous_text=False,
    )
    return [seg.text for seg in segments]


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    videos = sorted(VIDEO_DIR.glob("*.mp4"), key=lesson_number)
    manifest_path = OUT_DIR / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}

    for video in videos:
        n = lesson_number(video)
        name = f"{n:02d}_{slug_title(video)}.txt"
        out = OUT_DIR / name
        if out.exists() and name in manifest:
            print(f"skip {name}")
            continue
        t0 = time.time()
        idx = subtitle_stream_index(video)
        if idx is not None:
            source, raw = "embedded_subtitles", extract_subtitles(video, idx)
        else:
            source, raw = f"faster-whisper:{MODEL_NAME}", transcribe(video)
        text = clean_lines(raw)
        out.write_text(text + "\n", encoding="utf-8")
        manifest[name] = {
            "lesson": n,
            "video": video.name,
            "source": source,
            "word_count": len(text.split()),
            "seconds_to_process": round(time.time() - t0, 1),
        }
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
        print(f"done {name}  words={manifest[name]['word_count']}  via={source}  "
              f"t={manifest[name]['seconds_to_process']}s", flush=True)

    total = sum(v["word_count"] for v in manifest.values())
    print(f"ALL DONE: {len(manifest)} transcripts, {total} words")


if __name__ == "__main__":
    main()
