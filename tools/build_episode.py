#!/usr/bin/env python3
"""Turn a chaptered script (JSON) into an MP3 with ID3 chapters, using Piper TTS.

Script JSON format:
{"title": "Morning Cyber News - 2026-12-14",
 "chapters": [{"title": "Intro", "paragraphs": ["...", "..."]}, ...]}

Usage:
  python3 build_episode.py script.json out.mp3 --voice /path/en_GB-cori-high.onnx
"""
import argparse, json, os, subprocess, tempfile, wave

ap = argparse.ArgumentParser()
ap.add_argument("script")
ap.add_argument("out")
ap.add_argument("--voice", required=True)
ap.add_argument("--bitrate", default="48k")
ap.add_argument("--sentence-silence", default="0.32", help="pause after each sentence (s)")
ap.add_argument("--length-scale", default="1.05", help=">1 speaks a bit slower")
ap.add_argument("--paragraph-pause", type=float, default=0.65)
ap.add_argument("--chapter-pause", type=float, default=1.4)
a = ap.parse_args()

data = json.load(open(a.script, encoding="utf-8"))
tmp = tempfile.mkdtemp()
rate = None
parts, chapters, t = [], [], 0.0


def silence(path, secs, sr):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b"\x00\x00" * int(secs * sr))


def dur(path):
    with wave.open(path) as w:
        return w.getnframes() / w.getframerate(), w.getframerate()


n = 0
for ch in data["chapters"]:
    start = t
    for para in ch["paragraphs"]:
        para = " ".join(para.split())
        if not para:
            continue
        p = os.path.join(tmp, f"p{n:04d}.wav"); n += 1
        subprocess.run(["python3", "-m", "piper", "-m", a.voice, "-f", p,
                        "--sentence-silence", a.sentence_silence, "--length-scale", a.length_scale],
                       input=para, text=True, check=True, capture_output=True)
        d, rate = dur(p)
        parts.append(p); t += d
        s = os.path.join(tmp, f"s{n:04d}.wav")
        silence(s, a.paragraph_pause, rate); parts.append(s); t += a.paragraph_pause
    s = os.path.join(tmp, f"c{n:04d}.wav")
    silence(s, a.chapter_pause, rate); parts.append(s); t += a.chapter_pause
    chapters.append((ch["title"], start, t))

lst = os.path.join(tmp, "list.txt")
with open(lst, "w") as f:
    for p in parts:
        f.write(f"file '{p}'\n")
meta = os.path.join(tmp, "meta.txt")
with open(meta, "w", encoding="utf-8") as f:
    f.write(";FFMETADATA1\n")
    f.write(f"title={data['title']}\nartist=Morning Cyber News\nalbum=Morning Cyber News\ngenre=Podcast\n")
    for title, s, e in chapters:
        title = title.replace("=", "\\=").replace(";", "\\;").replace("#", "\\#")
        f.write(f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={int(s*1000)}\nEND={int(e*1000)}\ntitle={title}\n")

subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                "-i", meta, "-map_metadata", "1", "-map_chapters", "1", "-ac", "1",
                "-codec:a", "libmp3lame", "-b:a", a.bitrate, "-id3v2_version", "3", a.out], check=True)
print(json.dumps({"out": a.out, "seconds": round(t), "chapters": [c[0] for c in chapters]}))
