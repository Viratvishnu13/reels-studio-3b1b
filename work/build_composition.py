"""Generate the 3Blue1Brown HyperFrames composition (work/reel/index.html) from Whisper JSON."""

from __future__ import annotations

import json
import html
from pathlib import Path

WORK = Path("/home/antigravity/reels-studio/work")
OUT_HTML = WORK / "reel" / "index.html"
TOTAL_DURATION = 50.92

# Clean spelling fixes for Whisper transcription while keeping exact word timestamps
CORRECTIONS = {
    "climb,": "Cline,",
    "climb": "Cline",
    "open": "open",
    "claude": "Claude",
    "cursor": "Cursor",
    "terminal": "Terminal",
    "bench.": "Bench.",
    "bench": "Bench",
}

PHRASE_REPLACEMENTS = [
    (["open", "code,"], ["OpenCode,"]),
    (["open", "code"], ["OpenCode"]),
    (["open", "hands,"], ["OpenHands,"]),
    (["open", "hands"], ["OpenHands"]),
    (["open", "claw,"], ["OpenClaw,"]),
    (["open", "claw"], ["OpenClaw"]),
    (["terminal", "bench."], ["Terminal-Bench."]),
    (["terminal", "bench"], ["Terminal-Bench"]),
]


def load_words() -> list[dict]:
    data = json.loads((WORK / "voice.json").read_text(encoding="utf-8"))
    raw: list[dict] = []
    for seg in data.get("segments", []):
        for w in seg.get("words", []):
            text = w["word"].strip()
            if not text:
                continue
            raw.append({
                "word": text,
                "start": float(w["start"]),
                "end": float(w["end"]),
            })

    # Apply multi-word phrase replacements while preserving start/end span
    cleaned: list[dict] = []
    i = 0
    while i < len(raw):
        matched = False
        for src, dst in PHRASE_REPLACEMENTS:
            n = len(src)
            if i + n <= len(raw):
                window = [raw[i + k]["word"].lower().strip() for k in range(n)]
                if window == src:
                    cleaned.append({
                        "word": dst[0],
                        "start": raw[i]["start"],
                        "end": raw[i + n - 1]["end"],
                    })
                    i += n
                    matched = True
                    break
        if matched:
            continue
        w = raw[i]
        key = w["word"].lower().strip()
        fixed = CORRECTIONS.get(key, w["word"])
        cleaned.append({"word": fixed, "start": w["start"], "end": w["end"]})
        i += 1
    return cleaned


def chunk_words(words: list[dict], max_words: int = 4) -> list[list[dict]]:
    chunks: list[list[dict]] = []
    cur: list[dict] = []
    for w in words:
        cur.append(w)
        ends = w["word"].endswith((".", "!", "?", "—"))
        if len(cur) >= max_words or ends:
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def find_time(words: list[dict], needle: str, default: float) -> float:
    nl = needle.lower()
    for w in words:
        if nl in w["word"].lower():
            return float(w["start"])
    return default


def build_captions_json(words: list[dict]) -> str:
    chunks = chunk_words(words, max_words=4)
    return json.dumps(chunks, ensure_ascii=False)


def main() -> None:
    words = load_words()
    captions_json = build_captions_json(words)

    # Key Whisper timestamps for visual choreography
    t_wrong = find_time(words, "wrong", 2.70)
    t_raw = find_time(words, "raw", 3.62)
    t_harness = find_time(words, "harness", 6.20)
    t_memory = find_time(words, "memory", 7.10)
    t_tools = find_time(words, "tools", 7.80)
    t_guardrails = find_time(words, "guardrails", 8.80)
    t_change = find_time(words, "change", 10.16)
    t_52 = find_time(words, "52", 12.60)
    t_66 = find_time(words, "66", 14.00)
    t_closed = find_time(words, "closed", 17.08)
    t_opencode = find_time(words, "opencode", 26.66)
    t_openhands = find_time(words, "openhands", 27.50)
    t_cline = find_time(words, "cline", 28.38)
    t_openclaw = find_time(words, "openclaw", 29.14)
    t_catch = find_time(words, "catch", 32.50)
    t_compound = find_time(words, "compound", 36.70)
    t_skill = find_time(words, "reusable", 40.00)
    t_given = find_time(words, "given", 42.72)
    t_crosses = find_time(words, "crosses", 44.60)
    t_wins = find_time(words, "wins", 48.90)

    # Suppress unused warning in editor
    _ = html.escape

    html_doc = f"""<!doctype html>
<html lang="en" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      :root {{
        --bg: #0B0E14;
        --bg-vignette: #151C28;
        --blue: #58C4DD;
        --yellow: #F4D35E;
        --teal: #83C167;
        --coral: #FC6255;
        --neutral: #C8D1DC;
        --ink: #EAEAEA;
        --font-sans: "DejaVu Sans", "Liberation Sans", sans-serif;
        --font-math: "Georgia", "DejaVu Serif", serif;
      }}
      * {{
        margin: 0;
        padding: 0;
        box-sizing: border-box;
      }}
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
          linear-gradient(to right, rgba(255,255,255,0.055) 1px, transparent 1px),
          linear-gradient(to bottom, rgba(255,255,255,0.055) 1px, transparent 1px);
        background-size: 90px 90px;
        opacity: 0.9;
        pointer-events: none;
      }}
      #stage {{
        position: absolute;
        inset: 0;
        width: 1080px;
        height: 1920px;
        transform-origin: 540px 800px;
      }}
      .scene {{
        position: absolute;
        left: 70px;
        top: 240px;
        width: 900px;
        height: 1060px;
        opacity: 0;
        pointer-events: none;
      }}
      .eyebrow {{
        position: absolute;
        top: 185px;
        left: 80px;
        width: 880px;
        text-align: center;
        font-family: var(--font-sans);
        font-size: 28px;
        font-weight: 700;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: var(--neutral);
        opacity: 0.78;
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
        pointer-events: none;
      }}
      #caption-text {{
        font-family: var(--font-sans);
        font-size: 56px;
        font-weight: 700;
        line-height: 1.18;
        color: var(--ink);
        text-shadow:
          0 3px 0 #0A0D12,
          3px 0 0 #0A0D12,
          -3px 0 0 #0A0D12,
          0 -3px 0 #0A0D12,
          0 10px 26px rgba(0, 0, 0, 0.85);
      }}
      .cap-word {{
        display: inline-block;
        margin: 0 7px;
        transition: none;
      }}
      .cap-word.active {{
        color: var(--yellow);
      }}
      .math {{
        font-family: var(--font-math);
        font-style: italic;
      }}
      .glow-blue {{
        filter: drop-shadow(0 0 18px rgba(88, 196, 221, 0.55));
      }}
      .glow-yellow {{
        filter: drop-shadow(0 0 18px rgba(244, 211, 94, 0.65));
      }}
      .glow-coral {{
        filter: drop-shadow(0 0 16px rgba(252, 98, 85, 0.55));
      }}
      .glow-teal {{
        filter: drop-shadow(0 0 18px rgba(131, 193, 103, 0.6));
      }}
      #progress-bar {{
        position: absolute;
        left: 0;
        bottom: 0;
        height: 8px;
        width: 1080px;
        background: rgba(255,255,255,0.08);
      }}
      #progress-fill {{
        height: 100%;
        width: 0%;
        background: linear-gradient(90deg, var(--blue), var(--yellow));
      }}
      #catch-flash {{
        position: absolute;
        inset: 0;
        background: radial-gradient(circle at 50% 45%, rgba(244,211,94,0.22), transparent 60%);
        opacity: 0;
        pointer-events: none;
      }}
    </style>
  </head>
  <body>
    <div
      id="root"
      data-composition-id="main"
      data-start="0"
      data-duration="{TOTAL_DURATION}"
      data-width="1080"
      data-height="1920"
    >
      <audio id="audio" src="assets/audio.m4a" data-start="0" data-duration="{TOTAL_DURATION}" data-track-index="1"></audio>
      <div id="grid-bg"></div>
      <div id="catch-flash"></div>

      <div class="eyebrow" id="eyebrow">OPEN vs CLOSED · AGENT HARNESSES</div>

      <div id="stage">
        <!-- SCENE 1: HOOK (0 -> 3.5s) -->
        <div id="scene1" class="scene">
          <svg viewBox="0 0 960 1140" width="900" height="1060">
            <!-- Faint polar guide circles -->
            <circle cx="480" cy="520" r="300" fill="none" stroke="rgba(255,255,255,0.07)" stroke-width="2" stroke-dasharray="10 12" />
            <circle cx="480" cy="520" r="210" fill="none" stroke="rgba(88,196,221,0.18)" stroke-width="2" />

            <!-- Neural Model Core -->
            <g id="s1-core" class="glow-blue">
              <circle cx="480" cy="520" r="145" fill="#101826" stroke="#58C4DD" stroke-width="6" />
              <circle cx="480" cy="520" r="88" fill="none" stroke="#58C4DD" stroke-width="3" opacity="0.6" />
              <!-- Inner geometric nodes -->
              <line x1="420" y1="470" x2="540" y2="470" stroke="#58C4DD" stroke-width="3" opacity="0.7" />
              <line x1="420" y1="470" x2="480" y2="575" stroke="#58C4DD" stroke-width="3" opacity="0.7" />
              <line x1="540" y1="470" x2="480" y2="575" stroke="#58C4DD" stroke-width="3" opacity="0.7" />
              <circle cx="420" cy="470" r="12" fill="#58C4DD" />
              <circle cx="540" cy="470" r="12" fill="#58C4DD" />
              <circle cx="480" cy="575" r="12" fill="#F4D35E" />
              <text x="480" y="725" text-anchor="middle" fill="#EAEAEA" font-size="44" font-weight="700" letter-spacing="4">AI MODEL</text>
            </g>

            <!-- Crossed-out X & WRONG BET punch -->
            <g id="s1-wrong" opacity="0" class="glow-coral">
              <rect x="290" y="330" width="380" height="380" rx="28" fill="none" stroke="#FC6255" stroke-width="8" />
              <line x1="330" y1="370" x2="630" y2="670" stroke="#FC6255" stroke-width="14" stroke-linecap="round" />
              <line x1="630" y1="370" x2="330" y2="670" stroke="#FC6255" stroke-width="14" stroke-linecap="round" />
              <rect x="255" y="790" width="450" height="92" rx="18" fill="#1E1014" stroke="#FC6255" stroke-width="4" />
              <text x="480" y="852" text-anchor="middle" fill="#FC6255" font-size="46" font-weight="800" letter-spacing="4">WRONG BET.</text>
            </g>

            <text id="s1-q" x="480" y="210" text-anchor="middle" fill="#C8D1DC" font-size="38" font-weight="600" opacity="0">
              What actually makes an agent win?
            </text>
          </svg>
        </div>

        <!-- SCENE 2: HARNESS ANATOMY + TERMINAL-BENCH PROOF (3.5 -> 17.0s) -->
        <div id="scene2" class="scene">
          <svg viewBox="0 0 960 1140" width="960" height="1140">
            <!-- Part A: Orbiting Harness Rings -->
            <g id="s2-anatomy">
              <text x="480" y="130" text-anchor="middle" fill="#EAEAEA" font-size="46" font-weight="700">
                The <tspan fill="#F4D35E">Harness</tspan> Wraps the Engine
              </text>

              <circle cx="480" cy="520" r="88" fill="#101826" stroke="#58C4DD" stroke-width="5" class="glow-blue" />
              <text x="480" y="532" text-anchor="middle" fill="#EAEAEA" font-size="30" font-weight="700">MODEL</text>

              <g id="ring-memory" opacity="0">
                <circle cx="480" cy="520" r="170" fill="none" stroke="#58C4DD" stroke-width="6" stroke-dasharray="1068" stroke-dashoffset="0" class="glow-blue" />
                <rect x="372" y="302" width="216" height="52" rx="12" fill="#0B0E14" stroke="#58C4DD" stroke-width="3" />
                <text x="480" y="338" text-anchor="middle" fill="#58C4DD" font-size="28" font-weight="700">MEMORY</text>
              </g>

              <g id="ring-tools" opacity="0">
                <circle cx="480" cy="520" r="245" fill="none" stroke="#F4D35E" stroke-width="6" stroke-dasharray="1540" stroke-dashoffset="0" class="glow-yellow" />
                <rect x="650" y="494" width="180" height="52" rx="12" fill="#0B0E14" stroke="#F4D35E" stroke-width="3" />
                <text x="740" y="530" text-anchor="middle" fill="#F4D35E" font-size="28" font-weight="700">TOOLS</text>
              </g>

              <g id="ring-guardrails" opacity="0">
                <circle cx="480" cy="520" r="320" fill="none" stroke="#83C167" stroke-width="6" stroke-dasharray="2010" stroke-dashoffset="0" class="glow-teal" />
                <rect x="348" y="814" width="264" height="52" rx="12" fill="#0B0E14" stroke="#83C167" stroke-width="3" />
                <text x="480" y="850" text-anchor="middle" fill="#83C167" font-size="28" font-weight="700">GUARDRAILS</text>
              </g>
            </g>

            <!-- Part B: Terminal-Bench 52.8% -> 66.5% Proof -->
            <g id="s2-bench" opacity="0">
              <text x="480" y="160" text-anchor="middle" fill="#EAEAEA" font-size="44" font-weight="700">
                Same Model · <tspan fill="#F4D35E">Terminal-Bench</tspan>
              </text>
              <text x="480" y="218" text-anchor="middle" fill="#C8D1DC" font-size="30" class="math">
                only the harness changed
              </text>

              <!-- Baseline & Axes -->
              <line x1="150" y1="810" x2="810" y2="810" stroke="#C8D1DC" stroke-width="4" />
              <line x1="150" y1="810" x2="150" y2="330" stroke="#C8D1DC" stroke-width="4" />
              <text x="125" y="360" text-anchor="end" fill="#8B96A5" font-size="24">80%</text>
              <text x="125" y="590" text-anchor="end" fill="#8B96A5" font-size="24">40%</text>
              <text x="125" y="818" text-anchor="end" fill="#8B96A5" font-size="24">0%</text>

              <!-- Bar 1: 52.8% -->
              <rect id="bar-before" x="255" y="810" width="170" height="0" rx="10" fill="#4A5568" stroke="#C8D1DC" stroke-width="3" />
              <text id="lbl-before" x="340" y="470" text-anchor="middle" fill="#C8D1DC" font-size="48" font-weight="800" opacity="0">52.8%</text>
              <text x="340" y="868" text-anchor="middle" fill="#C8D1DC" font-size="30" font-weight="600">Default</text>

              <!-- Bar 2: 66.5% -->
              <rect id="bar-after" x="535" y="810" width="170" height="0" rx="10" fill="#58C4DD" stroke="#F4D35E" stroke-width="4" class="glow-blue" />
              <text id="lbl-after" x="620" y="388" text-anchor="middle" fill="#F4D35E" font-size="54" font-weight="800" opacity="0">66.5%</text>
              <text x="620" y="868" text-anchor="middle" fill="#58C4DD" font-size="30" font-weight="700">Tuned</text>

              <!-- Delta Badge -->
              <g id="delta-badge" opacity="0">
                <rect x="315" y="920" width="330" height="76" rx="16" fill="#112217" stroke="#83C167" stroke-width="4" class="glow-teal" />
                <text x="480" y="970" text-anchor="middle" fill="#83C167" font-size="36" font-weight="800" class="math">Δ = +13.7 pts</text>
              </g>
            </g>
          </svg>
        </div>

        <!-- SCENE 3, 4, 5: UNIFIED 3B1B GRAPH CANVAS (17.0 -> 50.92s) -->
        <div id="scene-graph" class="scene">
          <svg viewBox="0 0 960 1140" width="900" height="1060">
            <!-- Header title that morphs per beat -->
            <text id="g-title-1" x="480" y="100" text-anchor="middle" fill="#EAEAEA" font-size="46" font-weight="700">
              <tspan fill="#FC6255">Closed</tspan> vs <tspan fill="#83C167">Open</tspan> Harness
            </text>
            <text id="g-title-catch" x="480" y="100" text-anchor="middle" fill="#F4D35E" font-size="54" font-weight="800" opacity="0" class="glow-yellow">
              Here’s the catch.
            </text>
            <text id="g-title-payoff" x="480" y="100" text-anchor="middle" fill="#58C4DD" font-size="46" font-weight="800" opacity="0" class="glow-blue">
              Compounding Always Wins
            </text>

            <!-- Equation subtitle -->
            <text id="g-eq-linear" x="150" y="185" fill="#FC6255" font-size="32" class="math" opacity="0">
              Closed: y = m·t + b
            </text>
            <text id="g-eq-exp" x="150" y="232" fill="#83C167" font-size="32" class="math" opacity="0">
              Open: f(t) = Σ skills
            </text>

            <!-- Coordinate Axes -->
            <g id="g-axes">
              <line x1="120" y1="860" x2="835" y2="860" stroke="#C8D1DC" stroke-width="4" />
              <line x1="120" y1="860" x2="120" y2="280" stroke="#C8D1DC" stroke-width="4" />
              <!-- Arrowheads -->
              <polygon points="835,860 815,848 815,872" fill="#C8D1DC" />
              <polygon points="120,280 108,300 132,300" fill="#C8D1DC" />
              <text x="800" y="908" text-anchor="end" fill="#C8D1DC" font-size="29" class="math">Time (t)</text>
              <text x="145" y="308" text-anchor="start" fill="#C8D1DC" font-size="29" class="math">Capability</text>
            </g>

            <!-- Subtle faint horizontal grid inside graph -->
            <g stroke="rgba(255,255,255,0.06)" stroke-width="1.5">
              <line x1="120" y1="715" x2="820" y2="715" />
              <line x1="120" y1="570" x2="820" y2="570" />
              <line x1="120" y1="425" x2="820" y2="425" />
            </g>

            <!-- Closed Linear Line -->
            <path
              id="line-closed"
              d="M 120 660 L 820 450"
              fill="none"
              stroke="#FC6255"
              stroke-width="8"
              stroke-linecap="round"
              stroke-dasharray="740"
              stroke-dashoffset="740"
              class="glow-coral"
            />

            <!-- Network edges connecting open-source nodes (appear on compound beat) -->
            <g id="open-edges" stroke="#58C4DD" stroke-width="3" opacity="0" class="glow-blue">
              <line x1="205" y1="795" x2="305" y2="755" />
              <line x1="305" y1="755" x2="395" y2="780" />
              <line x1="395" y1="780" x2="485" y2="690" />
              <line x1="305" y1="755" x2="485" y2="690" />
              <line x1="485" y1="690" x2="585" y2="600" />
              <line x1="395" y1="780" x2="585" y2="600" />
              <line x1="585" y1="600" x2="690" y2="475" />
              <line x1="585" y1="600" x2="765" y2="390" />
              <line x1="690" y1="475" x2="765" y2="390" />
              <line x1="485" y1="690" x2="690" y2="475" />
            </g>

            <!-- Open Exponential Compounding Curve -->
            <path
              id="line-open"
              d="M 120 820 C 280 805, 425 755, 545 635 C 645 535, 730 420, 825 295"
              fill="none"
              stroke="#83C167"
              stroke-width="9"
              stroke-linecap="round"
              stroke-dasharray="960"
              stroke-dashoffset="960"
              class="glow-teal"
            />

            <!-- Closed label pill placed well ABOVE line-closed (zero overlap) -->
            <g id="closed-labels" opacity="0">
              <rect x="145" y="455" width="340" height="92" rx="14" fill="#181014" stroke="#FC6255" stroke-width="3" />
              <text x="315" y="494" text-anchor="middle" fill="#FC6255" font-size="29" font-weight="800">CLOSED · 1 TEAM</text>
              <text x="315" y="530" text-anchor="middle" fill="#EAEAEA" font-size="28" font-weight="600">Claude Code · Cursor</text>
            </g>

            <!-- Open-source named nodes (28px+ labels) -->
            <g id="node-opencode" opacity="0">
              <circle cx="205" cy="795" r="14" fill="#58C4DD" stroke="#EAEAEA" stroke-width="3" />
              <text x="205" y="844" text-anchor="middle" fill="#EAEAEA" font-size="29" font-weight="700">OpenCode</text>
            </g>
            <g id="node-openhands" opacity="0">
              <circle cx="305" cy="755" r="14" fill="#58C4DD" stroke="#EAEAEA" stroke-width="3" />
              <text x="305" y="724" text-anchor="middle" fill="#EAEAEA" font-size="29" font-weight="700">OpenHands</text>
            </g>
            <g id="node-cline" opacity="0">
              <circle cx="395" cy="780" r="13" fill="#58C4DD" stroke="#EAEAEA" stroke-width="3" />
              <text x="415" y="832" text-anchor="middle" fill="#EAEAEA" font-size="29" font-weight="700">Cline</text>
            </g>
            <g id="node-openclaw" opacity="0">
              <circle cx="485" cy="690" r="15" fill="#58C4DD" stroke="#EAEAEA" stroke-width="3" />
              <text x="515" y="736" text-anchor="start" fill="#EAEAEA" font-size="29" font-weight="700">OpenClaw</text>
            </g>

            <!-- Extra ecosystem nodes joining on compounding beat -->
            <g id="extra-nodes" opacity="0">
              <circle cx="585" cy="600" r="13" fill="#83C167" stroke="#EAEAEA" stroke-width="2.5" />
              <text x="615" y="622" fill="#83C167" font-size="29" font-weight="700">+ Pi</text>

              <circle cx="690" cy="475" r="13" fill="#83C167" stroke="#EAEAEA" stroke-width="2.5" />
              <rect x="708" y="492" width="142" height="42" rx="10" fill="#0B0E14" stroke="#83C167" stroke-width="2" />
              <text x="779" y="523" text-anchor="middle" fill="#83C167" font-size="28" font-weight="700">+ Goose</text>

              <circle cx="765" cy="390" r="13" fill="#83C167" stroke="#EAEAEA" stroke-width="2.5" />
              <text x="748" y="362" text-anchor="end" fill="#83C167" font-size="28" font-weight="700">+ Hermes · Codex CLI</text>
            </g>

            <!-- Intersection Pulse Dot (clear opaque pill above strokes) -->
            <g id="cross-dot" opacity="0" class="glow-yellow">
              <circle cx="645" cy="502" r="42" fill="rgba(244,211,94,0.16)" stroke="#F4D35E" stroke-width="3" />
              <circle cx="645" cy="502" r="15" fill="#F4D35E" />
              <rect x="330" y="370" width="320" height="54" rx="12" fill="#0B0E14" stroke="#F4D35E" stroke-width="3" />
              <text x="490" y="407" text-anchor="middle" fill="#F4D35E" font-size="28" font-weight="800">CROSSOVER</text>
            </g>

            <!-- Bottom Payoff Banner (inside safe zone above captions) -->
            <g id="payoff-banner" opacity="0">
              <rect x="130" y="942" width="700" height="108" rx="20" fill="#0F1824" stroke="#58C4DD" stroke-width="4" class="glow-blue" />
              <text x="480" y="988" text-anchor="middle" fill="#C8D1DC" font-size="29" font-weight="600">
                Models get commoditized.
              </text>
              <text x="480" y="1032" text-anchor="middle" fill="#F4D35E" font-size="38" font-weight="800">
                The Open Harness Wins.
              </text>
            </g>
          </svg>
        </div>
      </div>

      <!-- Whisper-timed captions -->
      <div id="captions">
        <div id="caption-text"></div>
      </div>

      <div id="progress-bar"><div id="progress-fill"></div></div>
    </div>

    <script>
      const CAPTIONS = {captions_json};
      const captionEl = document.getElementById("caption-text");

      function renderCaptionAt(t) {{
        let activeChunk = null;
        for (let i = 0; i < CAPTIONS.length; i++) {{
          const chunk = CAPTIONS[i];
          const cStart = chunk[0].start - 0.08;
          const cEnd = chunk[chunk.length - 1].end + 0.18;
          if (t >= cStart && t <= cEnd) {{
            activeChunk = chunk;
            break;
          }}
        }}
        if (!activeChunk) {{
          captionEl.innerHTML = "";
          return;
        }}
        let html = "";
        for (const w of activeChunk) {{
          const isActive = t >= w.start - 0.04 && t <= w.end + 0.08;
          const cls = isActive ? "cap-word active" : "cap-word";
          const safe = w.word
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");
          html += `<span class="${{cls}}">${{safe}}</span>`;
        }}
        captionEl.innerHTML = html;
      }}

      const tl = gsap.timeline({{
        paused: true,
        onUpdate: () => renderCaptionAt(tl.time()),
      }});

      // Progress bar spans full reel
      tl.to("#progress-fill", {{ width: "100%", duration: {TOTAL_DURATION}, ease: "none" }}, 0);

      // SCENE 1: Hook (0.0 -> 3.55)
      tl.set("#scene1", {{ opacity: 1 }}, 0);
      tl.fromTo("#s1-core", {{ scale: 0.72, opacity: 0, transformOrigin: "480px 520px" }}, {{ scale: 1, opacity: 1, duration: 0.55, ease: "power3.out" }}, 0.05);
      tl.fromTo("#s1-q", {{ y: 20, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.45, ease: "power2.out" }}, 0.65);

      // Wrong bet punch
      tl.to("#s1-core", {{ opacity: 0.35, scale: 0.94, transformOrigin: "480px 520px", duration: 0.25 }}, {t_wrong:.2f});
      tl.fromTo("#s1-wrong", {{ scale: 1.15, opacity: 0, transformOrigin: "480px 520px" }}, {{ scale: 1, opacity: 1, duration: 0.26, ease: "back.out(1.6)" }}, {t_wrong:.2f});
      tl.to("#scene1", {{ opacity: 0, duration: 0.3 }}, {t_raw - 0.15:.2f});

      // SCENE 2A: Harness rings (3.5 -> 10.1)
      tl.set("#scene2", {{ opacity: 1 }}, {t_raw - 0.1:.2f});
      tl.fromTo("#s2-anatomy", {{ opacity: 0, scale: 0.92, transformOrigin: "480px 520px" }}, {{ opacity: 1, scale: 1, duration: 0.5, ease: "power3.out" }}, {t_raw:.2f});
      tl.fromTo("#ring-memory", {{ opacity: 0, scale: 0.85, transformOrigin: "480px 520px" }}, {{ opacity: 1, scale: 1, duration: 0.45, ease: "power3.out" }}, {t_memory:.2f});
      tl.fromTo("#ring-tools", {{ opacity: 0, scale: 0.85, transformOrigin: "480px 520px" }}, {{ opacity: 1, scale: 1, duration: 0.45, ease: "power3.out" }}, {t_tools:.2f});
      tl.fromTo("#ring-guardrails", {{ opacity: 0, scale: 0.85, transformOrigin: "480px 520px" }}, {{ opacity: 1, scale: 1, duration: 0.45, ease: "power3.out" }}, {t_guardrails:.2f});

      // Subtle ring focus pulse on "harness"
      tl.fromTo("#s2-anatomy", {{ scale: 1 }}, {{ scale: 1.03, duration: 0.25, yoyo: true, repeat: 1, transformOrigin: "480px 520px", immediateRender: false }}, {t_harness:.2f});

      // SCENE 2B: Terminal-Bench 52.8% -> 66.5%
      tl.to("#s2-anatomy", {{ opacity: 0, scale: 0.94, duration: 0.35 }}, {t_change:.2f});
      tl.fromTo("#s2-bench", {{ opacity: 0, y: 24 }}, {{ opacity: 1, y: 0, duration: 0.4, ease: "power3.out" }}, {t_change + 0.15:.2f});

      // Bar 1: 52.8% of 480px height scale (max 80% = 480px => 52.8/80*480 = 317px -> y=493)
      tl.to("#bar-before", {{ attr: {{ y: 493, height: 317 }}, duration: 0.7, ease: "power3.out" }}, {t_52 - 0.3:.2f});
      tl.to("#lbl-before", {{ opacity: 1, duration: 0.25 }}, {t_52:.2f});

      // Bar 2: 66.5% => 66.5/80*480 = 399px -> y=411
      tl.to("#bar-after", {{ attr: {{ y: 411, height: 399 }}, duration: 0.75, ease: "power3.out" }}, {t_66 - 0.3:.2f});
      tl.to("#lbl-after", {{ opacity: 1, duration: 0.25 }}, {t_66:.2f});
      tl.fromTo("#delta-badge", {{ opacity: 0, scale: 0.85, transformOrigin: "480px 960px" }}, {{ opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.4)" }}, {t_66 + 0.45:.2f});
      tl.to("#scene2", {{ opacity: 0, duration: 0.35 }}, {t_closed - 0.2:.2f});

      // SCENE 3-5: Unified 3Blue1Brown Graph (17.0 -> 50.92)
      tl.set("#scene-graph", {{ opacity: 1 }}, {t_closed - 0.1:.2f});
      tl.fromTo("#g-axes", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.45 }}, {t_closed - 0.05:.2f});
      tl.fromTo("#g-title-1", {{ opacity: 0, y: 18 }}, {{ opacity: 1, y: 0, duration: 0.4 }}, {t_closed:.2f});

      // Closed linear line draws steadily
      tl.to("#line-closed", {{ strokeDashoffset: 0, duration: 2.8, ease: "power2.out" }}, {t_closed + 0.4:.2f});
      tl.fromTo("#closed-labels", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.4 }}, {t_closed + 0.8:.2f});
      tl.to("#g-eq-linear", {{ opacity: 1, duration: 0.35 }}, {t_closed + 2.2:.2f});

      // Scattered Open-Source nodes pop in
      tl.fromTo("#node-opencode", {{ opacity: 0, scale: 0.5, transformOrigin: "210px 815px" }}, {{ opacity: 1, scale: 1, duration: 0.3, ease: "back.out(1.7)" }}, {t_opencode:.2f});
      tl.fromTo("#node-openhands", {{ opacity: 0, scale: 0.5, transformOrigin: "310px 770px" }}, {{ opacity: 1, scale: 1, duration: 0.3, ease: "back.out(1.7)" }}, {t_openhands:.2f});
      tl.fromTo("#node-cline", {{ opacity: 0, scale: 0.5, transformOrigin: "400px 795px" }}, {{ opacity: 1, scale: 1, duration: 0.3, ease: "back.out(1.7)" }}, {t_cline:.2f});
      tl.fromTo("#node-openclaw", {{ opacity: 0, scale: 0.5, transformOrigin: "495px 705px" }}, {{ opacity: 1, scale: 1, duration: 0.3, ease: "back.out(1.7)" }}, {t_openclaw:.2f});

      // PIVOT: "Here's the catch."
      tl.to("#catch-flash", {{ opacity: 1, duration: 0.14, yoyo: true, repeat: 1 }}, {t_catch - 0.08:.2f});
      tl.to("#g-title-1", {{ opacity: 0, duration: 0.15 }}, {t_catch - 0.1:.2f});
      tl.fromTo("#g-title-catch", {{ opacity: 0, scale: 0.88, transformOrigin: "480px 108px" }}, {{ opacity: 1, scale: 1, duration: 0.25, ease: "back.out(1.5)" }}, {t_catch - 0.05:.2f});
      tl.to("#stage", {{ scale: 1.05, duration: 0.25, ease: "power2.out" }}, {t_catch - 0.05:.2f});
      tl.to("#stage", {{ scale: 1.0, duration: 0.65, ease: "power2.inOut" }}, {t_catch + 0.45:.2f});

      // Compounding network snaps together
      tl.to("#open-edges", {{ opacity: 0.78, duration: 0.7, ease: "power2.out" }}, {t_compound:.2f});
      tl.fromTo("#extra-nodes", {{ opacity: 0, scale: 0.8, transformOrigin: "690px 490px" }}, {{ opacity: 1, scale: 1, duration: 0.5, ease: "back.out(1.4)" }}, {t_skill - 0.4:.2f});
      tl.to("#g-eq-exp", {{ opacity: 1, duration: 0.35 }}, {t_compound + 0.2:.2f});

      // Payoff title + exponential curve draws up and crosses straight line
      tl.to("#g-title-catch", {{ opacity: 0, duration: 0.2 }}, {t_given - 0.1:.2f});
      tl.to("#g-title-payoff", {{ opacity: 1, duration: 0.35 }}, {t_given:.2f});
      tl.to("#line-open", {{ strokeDashoffset: 0, duration: 2.6, ease: "power2.inOut" }}, {t_given:.2f});

      // Highlight crossover point
      tl.fromTo("#cross-dot", {{ opacity: 0, scale: 0.5, transformOrigin: "660px 510px" }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "back.out(1.6)" }}, {t_crosses:.2f});

      // Bottom payoff banner & gentle zoom-out hold
      tl.fromTo("#payoff-banner", {{ opacity: 0, y: 24 }}, {{ opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }}, {t_wins - 1.2:.2f});
      tl.to("#stage", {{ scale: 0.97, duration: 1.2, ease: "power2.out" }}, {t_wins - 0.2:.2f});

      // Keep timeline alive through end hold
      tl.to({{}}, {{ duration: 0.01 }}, {TOTAL_DURATION});

      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = tl;
      renderCaptionAt(0);
      tl.seek(0);
    </script>
  </body>
</html>
"""
    OUT_HTML.write_text(html_doc, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({len(html_doc)} bytes, {len(words)} words)")


if __name__ == "__main__":
    main()
