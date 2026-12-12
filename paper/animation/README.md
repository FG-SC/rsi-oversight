# Three-minute animation

A self-contained, 1920×1080 HTML animation for the AIAF submission. The frames are drawn from one clock, so any moment
can be paused, screenshotted, or recorded. The reference take runs **2:49**, under the 3:00 limit; the recording itself is not committed.

## View it

Open `index.html` in Chrome or Edge. For a local server:

```powershell
python -m http.server 8080
# http://localhost:8080/index.html
```

Controls: **Space** play/pause, **←/→** seek 5 s, **F** fullscreen, click the progress bar to scrub.

- `index.html?t=62&paused=1` freezes a frame (useful for screenshots).
- `index.html?record=1` hides the controls for recording.
- `index.html?t=0` starts at the beginning.

## Add the narration

Put the recorded MP3 at:

```
paper/animation/audio/narration.mp3
```

The page loads it automatically and syncs the timeline to `audio.currentTime`; no code change is needed. The scene
windows are timed to this **2:49** take. If you replace the MP3 with a different take, send me its duration and I will
retime the windows; otherwise the captions will drift.

## Record

1. Open `index.html`, click **Play**, press **F** for fullscreen.
2. Record the browser window at 1920×1080 (OBS, QuickTime, or the exporter below).
3. The MP3 is already in the page, so the recording includes narration.

For a reproducible MP4, after adding the MP3:

```powershell
node render.mjs --audio audio/narration.mp3 --out ../rsi-oversight-submission.mp4
```

`render.mjs` uses Playwright's video recording and ffmpeg to mux the MP3. It takes about 3 minutes plus encoding.

## Timing

| Time | Beat |
|---:|---|
| 00:00 | Title |
| 00:09 | The loop: evaluator → critic → lessons |
| 00:29 | Testbed: task-level split, frozen labels |
| 00:50 | CoT visible: AUC 1.000, too easy |
| 01:06 | Action-only: train 0.861, test 0.514 |
| 01:26 | Redacted + evidence: train 0.833, test 0.472 |
| 01:50 | Null supervision: content is not the lever |
| 02:08 | Adaptive editor: 3 of 4 rewrites drop to 0 |
| 02:30 | Finding: intervention effect, surface tell |
| 02:45 | Close |

The recording script is [`narration.md`](narration.md) (329 words, ~117 wpm).
