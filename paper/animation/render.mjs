#!/usr/bin/env node
/**
 * Record the animation to MP4, optionally muxing the narration MP3.
 *
 *   node render.mjs --audio audio/narration.mp3 --out ../submission.mp4
 *
 * Requires Playwright and ffmpeg on PATH. Records the real page for 3 minutes,
 * so it takes about 3 minutes plus encoding.
 */
import { chromium } from "playwright";
import { existsSync, mkdirSync, rmSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { spawnSync } from "node:child_process";

function arg(name, fallback = null) {
  const i = process.argv.indexOf(`--${name}`);
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : fallback;
}

const here = dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const audio = arg("audio", "audio/narration.mp3");
const out = resolve(arg("out", "../submission.mp4"));
const videoDir = resolve("runs/render");
rmSync(videoDir, { recursive: true, force: true });
mkdirSync(videoDir, { recursive: true });

const browser = await chromium.launch({
  headless: true,
  args: ["--autoplay-policy=no-user-gesture-required"],
});
const context = await browser.newContext({
  viewport: { width: 1920, height: 1080 },
  deviceScaleFactor: 1,
  recordVideo: { dir: videoDir, size: { width: 1920, height: 1080 } },
});
const page = await context.newPage();
const url = pathToFileURL(resolve(here, "index.html")).href + "?record=1";
console.log("recording", url);
await page.goto(url, { waitUntil: "load" });
await page.evaluate(() => window.__play());
await page.waitForFunction("window.__t >= window.__duration - 0.4", null, { timeout: 240_000 });
const video = page.video();
await page.waitForTimeout(800);
await context.close();
await browser.close();
const webm = await video.path();
console.log("video", webm);

if (!existsSync(webm)) {
  throw new Error("Playwright did not produce a video");
}

const haveAudio = existsSync(resolve(here, audio));
const args = ["-y", "-i", webm];
if (haveAudio) args.push("-i", resolve(here, audio));
args.push("-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart");
if (haveAudio) args.push("-c:a", "aac", "-shortest");
args.push(out);
console.log("ffmpeg", args.join(" "));
const ff = spawnSync("ffmpeg", args, { stdio: "inherit" });
if (ff.status !== 0) process.exit(ff.status || 1);
console.log("wrote", out);
