"""Synthesize a clean ambient pulse bed + restrained 3B1B-style SFX mixed under voice.wav."""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path
import wave

import numpy as np

WORK = Path("/home/antigravity/reels-studio/work")
SR = 44100


def read_wav_stereo(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        assert wf.getnchannels() == 2, "Expected stereo WAV"
        assert wf.getsampwidth() == 2, "Expected 16-bit PCM"
        sr = wf.getframerate()
        assert sr == SR, f"Expected {SR}Hz, got {sr}"
        raw = wf.readframes(wf.getnframes())
    data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    return data.reshape(-1, 2)


def write_wav_stereo(path: Path, samples: np.ndarray) -> None:
    clipped = np.clip(samples, -0.99, 0.99)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def add_stereo(buf: np.ndarray, start_sec: float, mono: np.ndarray, gain: float = 1.0, pan: float = 0.0) -> None:
    idx = int(start_sec * SR)
    if idx >= len(buf):
        return
    end = min(len(buf), idx + len(mono))
    chunk = mono[: end - idx] * gain
    left_g = math.cos((pan + 1.0) * math.pi / 4.0)
    right_g = math.sin((pan + 1.0) * math.pi / 4.0)
    buf[idx:end, 0] += chunk * left_g
    buf[idx:end, 1] += chunk * right_g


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


def chalk_swoosh(dur: float = 0.22, seed: int = 7) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    noise = rng.normal(0, 1, n)
    # Simple moving-average smoothing to soften harsh highs
    kernel = np.ones(14) / 14.0
    smooth = np.convolve(noise, kernel, mode="same")
    env = np.sin(np.pi * (t / dur)) ** 1.8
    return smooth * env * 1.6


def riser(dur: float = 1.1) -> np.ndarray:
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    freq = 120.0 * (4.0 ** (t / dur))
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    env = (t / dur) ** 2.2 * np.minimum(1.0, (dur - t) / 0.04)
    return (0.65 * np.sin(phase) + 0.35 * np.sin(phase * 1.01)) * env


def ambient_pad_bed(total_sec: float) -> np.ndarray:
    n = int(SR * total_sec)
    t = np.linspace(0, total_sec, n, endpoint=False)
    bed = np.zeros((n, 2), dtype=np.float32)

    # Subtle 92 BPM minimal dark-synth pulse (D minor9 vibe)
    bpm = 92.0
    beat_sec = 60.0 / bpm
    chords = [
        [73.42, 110.00, 174.61, 220.00],  # Dm
        [58.27, 116.54, 174.61, 233.08],  # Bb
        [65.41, 130.81, 196.00, 261.63],  # C
        [55.00, 110.00, 164.81, 220.00],  # Am
    ]
    bar_sec = beat_sec * 4.0
    num_bars = int(math.ceil(total_sec / bar_sec))

    for bar in range(num_bars):
        start = int(bar * bar_sec * SR)
        end = min(n, int((bar + 1) * bar_sec * SR))
        if end <= start:
            break
        lt = t[start:end] - bar * bar_sec
        freqs = chords[bar % len(chords)]
        # Smooth crossfade envelope per bar
        dur = (end - start) / SR
        fade = np.minimum(1.0, lt / 0.35) * np.minimum(1.0, (dur - lt) / 0.35)
        sig_l = np.zeros_like(lt)
        sig_r = np.zeros_like(lt)
        for i, f in enumerate(freqs):
            detune = 1.0 + (i - 1.5) * 0.0018
            wave_l = np.sin(2 * np.pi * f * lt)
            wave_r = np.sin(2 * np.pi * (f * detune) * lt + 0.3)
            amp = 0.28 / len(freqs) if i > 0 else 0.40 / len(freqs)
            sig_l += wave_l * amp
            sig_r += wave_r * amp
        # Gentle quarter-note breathing pulse
        pulse = 0.72 + 0.28 * np.sin(2 * np.pi * (lt / beat_sec) - math.pi / 2) ** 2
        bed[start:end, 0] += sig_l * fade * pulse
        bed[start:end, 1] += sig_r * fade * pulse

    # Fade in first 0.5s, fade out last 1.2s
    fi = int(0.5 * SR)
    fo = int(1.2 * SR)
    bed[:fi] *= np.linspace(0, 1, fi)[:, None]
    bed[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return bed


def find_word_time(words: list[dict], target: str, default: float) -> float:
    target_l = target.lower()
    for w in words:
        if target_l in w["word"].lower():
            return float(w["start"])
    return default


def main() -> None:
    voice = read_wav_stereo(WORK / "voice.wav")
    voice_dur = len(voice) / SR
    tail_sec = 0.95
    total_sec = voice_dur + tail_sec
    total_n = int(SR * total_sec)

    mix = np.zeros((total_n, 2), dtype=np.float32)
    mix[: len(voice)] += voice

    # Ambient bed ~24 dB under voice
    pad = ambient_pad_bed(total_sec)
    mix += pad * 0.14

    # Load Whisper word timestamps for SFX cues
    words: list[dict] = []
    json_path = WORK / "voice.json"
    if json_path.exists():
        data = json.loads(json_path.read_text(encoding="utf-8"))
        for seg in data.get("segments", []):
            words.extend(seg.get("words", []))

    t_wrong = find_word_time(words, "wrong", 2.1)
    t_harness = find_word_time(words, "harness", 5.8)
    t_52 = find_word_time(words, "52", 10.5)
    t_66 = find_word_time(words, "66", 12.2)
    t_claude = find_word_time(words, "claude", 16.0)
    t_opencode = find_word_time(words, "opencode", 24.0)
    t_catch = find_word_time(words, "catch", 29.0)
    t_compound = find_word_time(words, "compound", 34.0)
    t_crosses = find_word_time(words, "crosses", 43.0)
    t_wins = find_word_time(words, "wins", 48.0)

    # Restrained SFX ~12-16 dB under voice
    add_stereo(mix, 0.02, bass_hit(0.6), gain=0.22)
    add_stereo(mix, max(0.0, t_wrong - 0.04), soft_tick(0.09, 280.0), gain=0.18)
    add_stereo(mix, max(0.0, t_harness - 0.08), chalk_swoosh(0.24, 1), gain=0.14)
    add_stereo(mix, max(0.0, t_52 - 0.02), soft_tick(0.07, 520.0), gain=0.14)
    add_stereo(mix, max(0.0, t_66 - 0.02), soft_tick(0.08, 780.0), gain=0.16)
    add_stereo(mix, max(0.0, t_claude - 0.08), chalk_swoosh(0.22, 2), gain=0.13)
    add_stereo(mix, max(0.0, t_opencode - 0.05), soft_tick(0.07, 600.0), gain=0.12)

    # Riser directly into "Here's the catch"
    add_stereo(mix, max(0.0, t_catch - 1.15), riser(1.1), gain=0.12)
    add_stereo(mix, max(0.0, t_catch - 0.02), bass_hit(0.65), gain=0.24)

    add_stereo(mix, max(0.0, t_compound - 0.06), chalk_swoosh(0.28, 3), gain=0.15)
    add_stereo(mix, max(0.0, t_crosses - 0.02), soft_tick(0.11, 880.0), gain=0.18)
    add_stereo(mix, max(0.0, t_wins - 0.05), bass_hit(0.75), gain=0.20)

    out_wav = WORK / "final_audio.wav"
    write_wav_stereo(out_wav, mix)

    # Encode clean AAC inside work/reel/assets/audio.m4a
    assets_dir = WORK / "reel" / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    out_m4a = assets_dir / "audio.m4a"
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(out_wav),
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
            str(out_m4a),
        ],
        check=True,
        capture_output=True,
    )
    print(f"Built audio bed: {out_m4a} ({total_sec:.2f}s)")


if __name__ == "__main__":
    main()
