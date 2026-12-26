Follow this for every reel in this folder.

# Reel Style Sheet: 3Blue1Brown Visuals × Cleo Abram / Varun Mayya / Aevy TV Narrative

## Narrative & Scripting Style
Combine three storytelling voices into one tight, zero-fluff script (35–55 seconds, ~100–145 spoken words):
- **Cleo Abram (Optimistic Curiosity & Clarity):** Open with a concrete, mind-expanding question or "what if" that feels urgent and hopeful. Explain complex mechanisms with one crisp, visual everyday analogy before naming any jargon.
- **Varun Mayya (Builder Mindset & Sharp Framing):** Cut throat-clearing completely. Speak directly to the viewer ("you", "here's what actually happens"). Frame insights around leverage, first principles, and contrarian truths ("everyone thinks X — it's actually Y").
- **Aevy TV (Retention & Proof Beats):** Structure the body as escalating micro-beats every 4–6 seconds: **Hook → Stakes/Twist → Visual Proof → Analogy/Mechanism → Payoff**. Insert a pattern-interrupt pivot ("Wait—it gets weirder." / "Here's the catch.") around the 40% mark.
- Never use filler greetings ("Hey guys", "In this video"). Every sentence must earn the next second.

## Pace
- **First 3 seconds (Hook):** New visual beat every **0.8–1.2 s** (3 distinct states inside the opening 3 seconds).
- **Middle (Explanation & Proof):** Hold each animated diagram long enough to breathe and morph — **1.8–2.8 s** per visual transformation, with a sub-element moving or highlighting **every 0.6–1.0 s** synced to the spoken keyword.
- **Climax / Twist (last 10 s):** Tighten back to **1.2–1.6 s** per beat as the equation/diagram resolves.
- **Ending:** Hold the final clean frame for **0.8–1.0 s** after the last spoken word.

## Transitions
- **Primary transition — Seamless Morph (`0.35–0.55 s`):** Prefer 3Blue1Brown-style continuous transformations over hard cuts: lines extend into axes, circles morph into curves, nodes split into trees, text slides cleanly to become a label.
- **Hard Cut (`0 ms`):** Use only on major narrative pivots ("Here's the catch.") or when jumping from an analogy to raw data, always paired with a soft whoosh or low thud.
- **Zoom Punch (`0.22–0.30 s`, scale `1.00 → 1.08`):** Use sparingly on key numbers or reveal words, synced directly to the Whisper word timestamp.
- **Cross-fade / Write-on:** Draw strokes via SVG `stroke-dashoffset` (`0.4–0.7 s`) and fade supporting labels (`0.25 s`) rather than flashing everything in at once.

## Animations (HyperFrames)
- **Visual grammar (3Blue1Brown):** Flat, razor-sharp 2D vector geometry with subtle depth layers (faint coordinate grid at `6–10%` opacity, glowing vector highlights via soft drop-shadow/blur). Never use cluttered stock textures or cheesy 3D spin transitions.
- **Easing:** Smooth mathematical curves — `cubic-bezier(0.22, 1, 0.36, 1)` (fast start, silky settle) for reveals and morphs; subtle spring overshoot (`max 1.04x`) only on hero numbers and callout badges.
- **Text & math motion:**
  - Equations/titles write in left-to-right or fade-slide up by `18–24 px` over `0.30 s`.
  - Highlight the exact variable, curve segment, or node being spoken about with a bright glow pulse and gently dim inactive elements to `35–45%` opacity (`focus dimming`).
- **Motion blur:** None on thin vector lines (keep diagrams crisp). Use gentle opacity trails only for fast-moving particles/dots along a curve.
- **Safe area (1080×1920):** Keep primary diagrams inside the central `920×1100` zone (`y = 260–1360 px`) so top/bottom YouTube Shorts and Reels UI never covers labels.

## Captions
- **Words per caption:** **2–4 words** per chunk (prefer breaking on natural phrase pauses).
- **Font:** Clean geometric sans-serif (`Inter`, `Space Grotesk`, or `DejaVu Sans` Bold) for captions; reserve serif/math font (`CMU Serif`, `STIX`, or `Georgia` Italic) strictly for equations, variables, and diagram labels.
- **Size & case:** `58–64 px` at `1080×1920`, sentence case (use ALL CAPS only for a single punch word like `NEVER` or `10×`).
- **Colour:** Primary text crisp off-white `#EAEAEA`; active spoken word highlighted in 3B1B Yellow `#F4D35E` or Cyan `#58C4DD` (never swap colors randomly mid-reel).
- **Backing & placement:** Centered horizontally at `y = 1480–1560 px` (above Shorts bottom UI), subtle dark outline (`3–4 px` `#0A0D12`) plus soft shadow so captions stay legible over diagrams without heavy opaque boxes.
- **Timing:** Drive strictly from Whisper word timestamps (`word_timestamps=True`).

## Colour (3Blue1Brown Palette)
- **Background:** Deep matte dark slate `#0B0E14` (or pure `#000000` with a faint `#1B2330` vignette). Subtle background coordinate grid lines at `#FFFFFF` with `0.06` opacity when showing graphs/geometry.
- **Primary Accent — 3B1B Blue:** `#58C4DD` (main vectors, primary curves, key concept nodes)
- **Highlight / Proof — 3B1B Yellow:** `#F4D35E` (active spoken word, aha-moment highlights, critical equations)
- **Secondary / Growth — Sage Teal:** `#83C167` (positive outcomes, solutions, verified metrics)
- **Contrast / Problem — Coral Red:** `#FC6255` (bottlenecks, myths, errors, warning curves)
- **Neutral Labels:** `#C8D1DC` (axes, secondary labels, ticks)
- **Rule:** Maximum **2 bright accents on screen at once** plus neutral white/slate to preserve high-contrast clarity.

## Sound
- **Voice:** Crisp, energetic, conversational narration normalized to **`-14 LUFS`** via FFmpeg `loudnorm`. Target pace: `~160–175 WPM` (slightly brisk, clear pauses before punchlines).
- **Background music:** Subtle ambient synth / minimal pulse bed (`85–105 BPM`, no vocals) sitting at **`-22 to -26 dB` below voice** (`-36 to -40 LUFS`), dipping smoothly during the key reveal.
- **Sound effects (quiet, `~12 dB` under voice):**
  - **Soft chalk/write swoosh** (`0.15 s`) on SVG path draw-ins and morph transitions.
  - **Clean muted pop/tick** on hero numbers, new nodes, and diagram callouts (not every single caption word).
  - **Low subtle bass hit** on the opening hook (at `0.0–0.2 s`) and the main twist/payoff.
  - **Short riser (`0.8–1.2 s`)** leading directly into the "Here's the catch" or final answer reveal.

## The First 3 Seconds (Shot by Shot)
- **0.0–0.9 s:** Dark canvas `#0B0E14` snaps alive with one crisp, moving visual hook (glowing curve, paradox counter, or bold single-line question). Subtle low bass hit on frame 1.
- **0.9–2.0 s:** First transformation — the core visual splits, zooms, or reveals the surprising contrast (e.g., expected line in `#FC6255` vs. actual curve in `#58C4DD`).
- **2.0–3.0 s:** Lock in the stakes label/question (max 4 words) and transition smoothly into Beat 1 of the explanation.

## Ending
- **Final 2–3 s:** Zoom gently out (`1.06 → 1.00`) to show the complete, unified diagram or equation resolved in one clean glance.
- **Closing line:** End with a crisp one-line takeaway (Cleo-style wonder or Varun-style mental model) or a tight loop back to the opening question.
- **Hold:** Let the final frame rest cleanly for **0.8–1.0 s** as the music fades out — no abrupt cut to black and no bloated "like and subscribe" outro.
