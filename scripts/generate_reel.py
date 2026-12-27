"""End-to-end parameterized 3Blue1Brown reel generator for local & GitHub Actions use.

Pipeline:
  1. Edge TTS narration -> FFmpeg loudnorm (-14 LUFS)
  2. Whisper word-level timestamps (JSON)
  3. Procedural ambient synth pad + restrained SFX bed -> audio.m4a
  4. Dynamic 1080x1920 3Blue1Brown HyperFrames HTML/SVG/GSAP composition
  5. hyperframes render -> export/reel-YYYY-MM-DD-HHMM.mp4
  6. Optional docs/gallery.json update for GitHub Pages
"""

from __future__ import annotations

import argparse
import html
import json
import math
import re
import shutil
import subprocess
import wave
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"
EXPORT_DIR = ROOT / "export"
DOCS_DIR = ROOT / "docs"
GALLERY_PATH = DOCS_DIR / "gallery.json"
SR = 44100

VOICE_MAP: dict[str, tuple[str, str, str]] = {
    "English - Male": ("en-US-AndrewNeural", "en", "base.en"),
    "English - Female": ("en-US-AvaNeural", "en", "base.en"),
    "Tamil - Male": ("ta-IN-ValluvarNeural", "ta", "small"),
    "Tamil - Female": ("ta-IN-PallaviNeural", "ta", "small"),
}

THEME_MAP: dict[str, dict[str, str]] = {
    "3B1B Blue": {"bg": "#0B0E14", "accent": "#58C4DD", "highlight": "#F4D35E"},
    "Sunset Gold": {"bg": "#110F18", "accent": "#F4A261", "highlight": "#FFE066"},
    "Neon Teal": {"bg": "#061114", "accent": "#2EE6A6", "highlight": "#58C4DD"},
    "Chalk Classic": {"bg": "#000000", "accent": "#EAEAEA", "highlight": "#F4D35E"},
}


def resolve_voice(voice_input: str) -> tuple[str, str, str]:
    """Return (edge_tts_voice_id, whisper_lang, whisper_model)."""
    cleaned = voice_input.strip()
    if cleaned in VOICE_MAP:
        return VOICE_MAP[cleaned]
    if cleaned.lower().startswith("ta-"):
        return (cleaned, "ta", "small")
    return (cleaned or "en-US-AndrewNeural", "en", "base.en")


def run(cmd: list[str], cwd: Path | None = None) -> None:
    print(f"$ {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=str(cwd) if cwd else None, check=True)


def probe_duration(media_path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        text=True,
    ).strip()
    return float(out)


def slugify(text: str, max_len: int = 40) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return slug[:max_len].rstrip("-") or "reel"


# ---------------------------------------------------------------------------
# Procedural audio bed & SFX
# ---------------------------------------------------------------------------

def read_wav_stereo(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    return (np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)


def write_wav_stereo(path: Path, samples: np.ndarray) -> None:
    pcm = (np.clip(samples, -0.99, 0.99) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def add_mono(buf: np.ndarray, start_sec: float, mono: np.ndarray, gain: float = 0.2) -> None:
    idx = max(0, int(start_sec * SR))
    if idx >= len(buf):
        return
    end = min(len(buf), idx + len(mono))
    chunk = mono[: end - idx] * gain
    buf[idx:end, 0] += chunk * 0.707
    buf[idx:end, 1] += chunk * 0.707


def bass_hit(dur: float = 0.55) -> np.ndarray:
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    freq = 95.0 * np.exp(-t * 6.5) + 42.0
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    env = np.exp(-t * 5.2) * np.minimum(1.0, t / 0.008)
    return np.sin(phase) * env


def soft_tick(dur: float = 0.08, f0: float = 640.0) -> np.ndarray:
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    env = np.exp(-t * 48.0) * np.minimum(1.0, t / 0.003)
    return (0.7 * np.sin(2 * np.pi * f0 * t) + 0.3 * np.sin(2 * np.pi * f0 * 1.5 * t)) * env


def ambient_pad_bed(total_sec: float) -> np.ndarray:
    n = int(SR * total_sec)
    t = np.linspace(0, total_sec, n, endpoint=False)
    bed = np.zeros((n, 2), dtype=np.float32)
    beat_sec = 60.0 / 92.0
    bar_sec = beat_sec * 4.0
    chords = [
        [73.42, 110.00, 174.61, 220.00],
        [58.27, 116.54, 174.61, 233.08],
        [65.41, 130.81, 196.00, 261.63],
        [55.00, 110.00, 164.81, 220.00],
    ]
    for bar in range(int(math.ceil(total_sec / bar_sec))):
        start = int(bar * bar_sec * SR)
        end = min(n, int((bar + 1) * bar_sec * SR))
        if end <= start:
            break
        lt = t[start:end] - bar * bar_sec
        dur = (end - start) / SR
        fade = np.minimum(1.0, lt / 0.35) * np.minimum(1.0, (dur - lt) / 0.35)
        sig_l = np.zeros_like(lt)
        sig_r = np.zeros_like(lt)
        for i, f in enumerate(chords[bar % len(chords)]):
            detune = 1.0 + (i - 1.5) * 0.0018
            amp = 0.28 / 4 if i > 0 else 0.40 / 4
            sig_l += np.sin(2 * np.pi * f * lt) * amp
            sig_r += np.sin(2 * np.pi * (f * detune) * lt + 0.3) * amp
        pulse = 0.72 + 0.28 * np.sin(2 * np.pi * (lt / beat_sec) - math.pi / 2) ** 2
        bed[start:end, 0] += sig_l * fade * pulse
        bed[start:end, 1] += sig_r * fade * pulse
    fi = min(int(0.5 * SR), n)
    fo = min(int(1.2 * SR), n)
    bed[:fi] *= np.linspace(0, 1, fi)[:, None]
    bed[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return bed


def build_audio_mix(voice_wav: Path, out_m4a: Path, beat_times: list[float], tail_sec: float = 0.95) -> float:
    voice = read_wav_stereo(voice_wav)
    total_sec = len(voice) / SR + tail_sec
    mix = np.zeros((int(SR * total_sec), 2), dtype=np.float32)
    mix[: len(voice)] += voice
    mix += ambient_pad_bed(total_sec) * 0.14
    add_mono(mix, 0.02, bass_hit(0.6), gain=0.22)
    for bt in beat_times[1:]:
        add_mono(mix, max(0.0, bt - 0.04), soft_tick(0.08, 660.0), gain=0.14)
    if total_sec > 2.0:
        add_mono(mix, total_sec - 1.2, bass_hit(0.65), gain=0.18)
    tmp_wav = out_m4a.with_suffix(".wav")
    write_wav_stereo(tmp_wav, mix)
    out_m4a.parent.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-y", "-i", str(tmp_wav), "-c:a", "aac", "-b:a", "192k", "-ar", "44100", str(out_m4a)])
    tmp_wav.unlink(missing_ok=True)
    return total_sec


# ---------------------------------------------------------------------------
# Dynamic 3Blue1Brown HyperFrames composition
# ---------------------------------------------------------------------------

def load_whisper_words(whisper_json: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    data = json.loads(whisper_json.read_text(encoding="utf-8"))
    words: list[dict[str, Any]] = []
    segments: list[dict[str, Any]] = []
    for seg in data.get("segments", []):
        text = str(seg.get("text", "")).strip()
        if text:
            segments.append({
                "text": text,
                "start": float(seg["start"]),
                "end": float(seg["end"]),
            })
        for w in seg.get("words", []):
            wt = str(w.get("word", "")).strip()
            if wt:
                words.append({
                    "word": wt,
                    "start": float(w["start"]),
                    "end": float(w["end"]),
                })
    return words, segments


def chunk_words(words: list[dict[str, Any]], max_words: int = 4) -> list[list[dict[str, Any]]]:
    chunks: list[list[dict[str, Any]]] = []
    cur: list[dict[str, Any]] = []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or w["word"].endswith((".", "!", "?", "—")):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def group_visual_beats(segments: list[dict[str, Any]], total_dur: float) -> list[dict[str, Any]]:
    """Group Whisper segments into 4-7 crisp visual beats for kinetic 3B1B cards."""
    if not segments:
        return [{"text": "Key Insight", "start": 0.0, "end": total_dur}]
    # Merge very short segments (<2.2s) with their neighbor for comfortable visual pacing
    beats: list[dict[str, Any]] = []
    for seg in segments:
        if beats and (beats[-1]["end"] - beats[-1]["start"]) < 2.2:
            beats[-1]["text"] = f"{beats[-1]['text']} {seg['text']}"
            beats[-1]["end"] = seg["end"]
        else:
            beats.append(dict(seg))
    return beats


def render_html_composition(
    *,
    title: str,
    eyebrow: str,
    accent: str,
    highlight: str = "#F4D35E",
    bg_color: str = "#0B0E14",
    caption_size: int = 56,
    words_per_chunk: int = 4,
    grid_opacity: float = 0.06,
    words: list[dict[str, Any]],
    beats: list[dict[str, Any]],
    total_duration: float,
    out_html: Path,
) -> None:
    captions_json = json.dumps(chunk_words(words, max_words=max(2, min(6, words_per_chunk))), ensure_ascii=False)
    beats_json = json.dumps(beats, ensure_ascii=False)
    safe_title = html.escape(title)
    safe_eyebrow = html.escape(eyebrow.upper())
    safe_accent = accent if re.fullmatch(r"#[0-9a-fA-F]{6}", accent) else "#58C4DD"
    safe_highlight = highlight if re.fullmatch(r"#[0-9a-fA-F]{6}", highlight) else "#F4D35E"
    safe_bg = bg_color if re.fullmatch(r"#[0-9a-fA-F]{6}", bg_color) else "#0B0E14"
    safe_cap_size = max(40, min(72, int(caption_size)))
    safe_grid = max(0.0, min(0.25, float(grid_opacity)))

    html_doc = f"""<!doctype html>
<html lang="en" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      :root {{
        --bg: {safe_bg};
        --bg-vignette: #151C28;
        --blue: {safe_accent};
        --yellow: {safe_highlight};
        --teal: #83C167;
        --coral: #FC6255;
        --neutral: #C8D1DC;
        --ink: #EAEAEA;
        --font-sans: "Noto Sans Tamil", "DejaVu Sans", "Liberation Sans", sans-serif;
        --font-math: "Georgia", "DejaVu Serif", serif;
      }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{
        width: 1080px;
        height: 1920px;
        overflow: hidden;
        background: var(--bg);
        font-family: var(--font-sans);
      }}
      #root {{
        position: relative;
        width: 1080px;
        height: 1920px;
        overflow: hidden;
        background: radial-gradient(circle at 50% 42%, var(--bg-vignette) 0%, var(--bg) 68%, #06080C 100%);
      }}
      #grid-bg {{
        position: absolute;
        inset: 0;
        background-image:
          linear-gradient(to right, rgba(255,255,255,{safe_grid:.3f}) 1px, transparent 1px),
          linear-gradient(to bottom, rgba(255,255,255,{safe_grid:.3f}) 1px, transparent 1px);
        background-size: 90px 90px;
        opacity: 0.9;
      }}
      .eyebrow {{
        position: absolute;
        top: 185px;
        left: 80px;
        width: 880px;
        text-align: center;
        font-size: 28px;
        font-weight: 700;
        letter-spacing: 0.14em;
        color: var(--neutral);
        opacity: 0.8;
      }}
      #stage {{
        position: absolute;
        left: 70px;
        top: 260px;
        width: 900px;
        height: 1020px;
      }}
      #beat-card {{
        position: absolute;
        left: 55px;
        top: 140px;
        width: 790px;
        height: 760px;
        border-radius: 28px;
        border: 3px solid rgba(88, 196, 221, 0.35);
        background: rgba(11, 14, 20, 0.78);
        padding: 58px 54px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        box-shadow: 0 24px 70px rgba(0,0,0,0.6), 0 0 40px rgba(88,196,221,0.12);
      }}
      #beat-index {{
        font-family: var(--font-math);
        font-style: italic;
        font-size: 32px;
        color: var(--yellow);
      }}
      #beat-text {{
        font-size: 48px;
        font-weight: 800;
        line-height: 1.24;
        color: var(--ink);
        letter-spacing: -0.01em;
      }}
      #beat-title {{
        font-size: 28px;
        font-weight: 600;
        color: var(--blue);
        opacity: 0.9;
      }}
      #wave-svg {{
        position: absolute;
        left: 0;
        top: 0;
        width: 900px;
        height: 1020px;
        pointer-events: none;
      }}
      #captions {{
        position: absolute;
        left: 80px;
        top: 1335px;
        width: 860px;
        height: 150px;
        display: flex;
        align-items: center;
        justify-content: center;
        text-align: center;
      }}
      #caption-text {{
        font-size: {safe_cap_size}px;
        font-weight: 700;
        line-height: 1.18;
        color: var(--ink);
        text-shadow: 0 3px 0 #0A0D12, 3px 0 0 #0A0D12, -3px 0 0 #0A0D12, 0 -3px 0 #0A0D12, 0 10px 26px rgba(0,0,0,0.85);
      }}
      .cap-word {{ display: inline-block; margin: 0 7px; }}
      .cap-word.active {{ color: var(--yellow); }}
      #progress-bar {{ position: absolute; left: 0; bottom: 0; height: 8px; width: 1080px; background: rgba(255,255,255,0.08); }}
      #progress-fill {{ height: 100%; width: 0%; background: linear-gradient(90deg, var(--blue), var(--yellow)); }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total_duration:.2f}" data-width="1080" data-height="1920">
      <audio id="audio" src="assets/audio.m4a" data-start="0" data-duration="{total_duration:.2f}" data-track-index="1"></audio>
      <div id="grid-bg"></div>
      <div class="eyebrow">{safe_eyebrow}</div>
      <div id="stage">
        <svg id="wave-svg" viewBox="0 0 900 1020">
          <circle id="orb-a" cx="170" cy="180" r="110" fill="none" stroke="{safe_accent}" stroke-width="3" opacity="0.28" />
          <circle id="orb-b" cx="735" cy="840" r="140" fill="none" stroke="#83C167" stroke-width="3" opacity="0.22" />
          <path id="curve" d="M 40 940 C 260 920, 460 800, 620 560 C 715 415, 790 250, 860 90" fill="none" stroke="{safe_accent}" stroke-width="6" opacity="0.25" stroke-dasharray="1100" stroke-dashoffset="1100" />
        </svg>
        <div id="beat-card">
          <div id="beat-index">Beat 01</div>
          <div id="beat-text">{safe_title}</div>
          <div id="beat-title">{safe_title}</div>
        </div>
      </div>
      <div id="captions"><div id="caption-text"></div></div>
      <div id="progress-bar"><div id="progress-fill"></div></div>
    </div>
    <script>
      const CAPTIONS = {captions_json};
      const BEATS = {beats_json};
      const ACCENTS = ["{safe_accent}", "#F4D35E", "#83C167", "#FC6255"];
      const capEl = document.getElementById("caption-text");
      const beatIdxEl = document.getElementById("beat-index");
      const beatTextEl = document.getElementById("beat-text");
      const beatCardEl = document.getElementById("beat-card");

      let lastBeatIdx = -1;

      function updateAt(t) {{
        // Update caption chunk + active word
        let activeChunk = null;
        for (const chunk of CAPTIONS) {{
          if (t >= chunk[0].start - 0.08 && t <= chunk[chunk.length - 1].end + 0.18) {{
            activeChunk = chunk;
            break;
          }}
        }}
        if (!activeChunk) {{
          capEl.innerHTML = "";
        }} else {{
          capEl.innerHTML = activeChunk.map(w => {{
            const active = t >= w.start - 0.04 && t <= w.end + 0.08;
            const safe = w.word.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
            return `<span class="cap-word ${{active ? "active" : ""}}">${{safe}}</span>`;
          }}).join("");
        }}

        // Update kinetic beat card
        let bIdx = 0;
        for (let i = 0; i < BEATS.length; i++) {{
          if (t >= BEATS[i].start - 0.05) bIdx = i;
        }}
        if (bIdx !== lastBeatIdx && BEATS[bIdx]) {{
          lastBeatIdx = bIdx;
          const color = ACCENTS[bIdx % ACCENTS.length];
          beatIdxEl.textContent = `Beat ${{String(bIdx + 1).padStart(2, "0")}} / ${{String(BEATS.length).padStart(2, "0")}}`;
          beatIdxEl.style.color = color;
          beatCardEl.style.borderColor = color;
          beatTextEl.textContent = BEATS[bIdx].text;
        }}
      }}

      const tl = gsap.timeline({{ paused: true, onUpdate: () => updateAt(tl.time()) }});
      tl.to("#progress-fill", {{ width: "100%", duration: {total_duration:.2f}, ease: "none" }}, 0);
      tl.to("#curve", {{ strokeDashoffset: 0, duration: {total_duration:.2f}, ease: "power1.inOut" }}, 0);
      tl.to("#orb-a", {{ attr: {{ cx: 250, cy: 260 }}, duration: {total_duration:.2f}, ease: "sine.inOut" }}, 0);
      tl.to("#orb-b", {{ attr: {{ cx: 660, cy: 760 }}, duration: {total_duration:.2f}, ease: "sine.inOut" }}, 0);
      tl.to({{}}, {{ duration: 0.01 }}, {total_duration:.2f});

      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = tl;
      updateAt(0);
      tl.seek(0);
    </script>
  </body>
</html>
"""
    out_html.write_text(html_doc, encoding="utf-8")


def update_gallery(
    *,
    video_filename: str,
    title: str,
    script: str,
    voice: str,
    duration_sec: float,
    size_bytes: int,
    created_at: str,
) -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    items: list[dict[str, Any]] = []
    if GALLERY_PATH.exists():
        try:
            items = json.loads(GALLERY_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            items = []

    video_rel = f"export/{video_filename}"
    entry = {
        "id": slugify(title) + "-" + video_filename.replace(".mp4", ""),
        "title": title,
        "video": video_rel,
        "filename": video_filename,
        "duration": round(duration_sec, 2),
        "size_mb": round(size_bytes / (1024 * 1024), 2),
        "voice": voice,
        "script": script,
        "created_at": created_at,
    }
    items = [item for item in items if item.get("filename") != video_filename]
    items.insert(0, entry)
    GALLERY_PATH.write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Copy MP4 into docs/export/ so GitHub Pages serves it directly with zero extra config
    docs_export = DOCS_DIR / "export"
    docs_export.mkdir(parents=True, exist_ok=True)
    src = EXPORT_DIR / video_filename
    if src.exists():
        shutil.copy2(src, docs_export / video_filename)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a 3Blue1Brown vertical reel.")
    parser.add_argument("--title", required=True, help="Reel title.")
    parser.add_argument("--script", required=True, help="Spoken script text.")
    parser.add_argument("--voice", default="English - Male", help="Voice choice (English/Tamil Male or Female, or Edge TTS ID).")
    parser.add_argument("--theme", default="3B1B Blue", help="Color theme preset.")
    parser.add_argument("--rate", default="+8%", help="Edge TTS speaking rate.")
    parser.add_argument("--accent", default="", help="Optional primary hex accent color override.")
    parser.add_argument("--highlight", default="", help="Optional active-word highlight hex color override.")
    parser.add_argument("--bg-color", default="", help="Optional background hex color override.")
    parser.add_argument("--caption-size", type=int, default=56, help="Caption font size in px (40-72).")
    parser.add_argument("--words-per-chunk", type=int, default=4, help="Words per caption chunk (2-6).")
    parser.add_argument("--grid-opacity", type=float, default=0.06, help="Grid opacity (0.0-0.25).")
    parser.add_argument("--eyebrow", default="3B1B REELS STUDIO", help="Small header label.")
    parser.add_argument("--whisper-model", default="", help="Optional Whisper model override.")
    parser.add_argument("--update-gallery", action="store_true", help="Update docs/gallery.json.")
    args = parser.parse_args()

    edge_voice, whisper_lang, default_model = resolve_voice(args.voice)
    whisper_model = args.whisper_model.strip() or default_model
    theme = THEME_MAP.get(args.theme, THEME_MAP["3B1B Blue"])
    accent = args.accent.strip() or theme["accent"]
    highlight = args.highlight.strip() or theme["highlight"]
    bg_color = args.bg_color.strip() or theme["bg"]

    print(f"Using voice={edge_voice} lang={whisper_lang} whisper={whisper_model} theme={args.theme}", flush=True)

    WORK.mkdir(parents=True, exist_ok=True)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Edge TTS -> loudnorm WAV
    voice_raw = WORK / "voice_raw.mp3"
    voice_wav = WORK / "voice.wav"
    run([
        "edge-tts",
        "--voice", edge_voice,
        "--rate", args.rate,
        "--text", args.script.strip(),
        "--write-media", str(voice_raw),
        "--write-subtitles", str(WORK / "voice.srt"),
    ])
    run([
        "ffmpeg", "-y", "-i", str(voice_raw),
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
        "-ar", "44100", "-ac", "2",
        str(voice_wav),
    ])

    # 2. Whisper word-level timestamps (auto multilingual for Tamil)
    run([
        "whisper", str(voice_wav),
        "--model", whisper_model,
        "--language", whisper_lang,
        "--output_format", "json",
        "--word_timestamps", "True",
        "--output_dir", str(WORK),
    ])
    words, segments = load_whisper_words(WORK / "voice.json")

    # 3. Audio bed + SFX
    voice_dur = probe_duration(voice_wav)
    beats = group_visual_beats(segments, voice_dur)
    reel_dir = WORK / "reel"
    assets_dir = reel_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    total_dur = build_audio_mix(voice_wav, assets_dir / "audio.m4a", [b["start"] for b in beats])

    # 4. Build HyperFrames composition
    render_html_composition(
        title=args.title,
        eyebrow=args.eyebrow,
        accent=accent,
        highlight=highlight,
        bg_color=bg_color,
        caption_size=args.caption_size,
        words_per_chunk=args.words_per_chunk,
        grid_opacity=args.grid_opacity,
        words=words,
        beats=beats,
        total_duration=total_dur,
        out_html=reel_dir / "index.html",
    )

    # 5. Render MP4 via HyperFrames
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d-%H%M")
    filename = f"reel-{stamp}.mp4"
    out_mp4 = EXPORT_DIR / filename
    run(["hyperframes", "render", "--output", str(out_mp4)], cwd=reel_dir)

    final_dur = probe_duration(out_mp4)
    size_bytes = out_mp4.stat().st_size
    print(f"Rendered {out_mp4} ({final_dur:.2f}s, {size_bytes / (1024*1024):.2f} MB)")

    if args.update_gallery:
        update_gallery(
            video_filename=filename,
            title=args.title,
            script=args.script.strip(),
            voice=args.voice,
            duration_sec=final_dur,
            size_bytes=size_bytes,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        print(f"Updated {GALLERY_PATH}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
