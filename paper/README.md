# Paper and animation

## Submission paper

- [`submission.pdf`](submission.pdf) — final 2-page PDF, AIAF Brazil 2026.
- [`submission.tex`](submission.tex) — LaTeX source.
- [`submission.md`](submission.md) — long-form draft used to write the paper.

The paper is exactly 2 pages (US Letter, 10 pt, 0.55 in margins), following the AIAF rule used by the
constitutional submission. It covers the question, testbed, protocol, both audits, related work, limitations, and the
code/data statement.

## Three-minute animation

- [`animation/index.html`](animation/index.html) — self-contained 1920×1080 animation, 3:00.
- [`animation/poster.png`](animation/poster.png) — title frame.
- [`animation/README.md`](animation/README.md) — controls, timing, recording.
- [`animation/narration.md`](animation/narration.md) — narration script.
- [`animation/audio/`](animation/audio/) — drop `narration.mp3` here; the page loads it automatically.
- [`animation/render.mjs`](animation/render.mjs) — Playwright + ffmpeg MP4 exporter.

Open `animation/index.html` in Chrome/Edge, click Play, press F. Add `?record=1` to hide controls.
