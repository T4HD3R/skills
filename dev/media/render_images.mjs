#!/usr/bin/env node
/**
 * Render assets/*.jpg from the HTML sources in dev/media/sources/.
 *
 *   node dev/media/render_images.mjs
 *
 * Uses headless Chrome and ffmpeg. Not part of any skill package.
 */
import { spawn } from "node:child_process";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, "../..");
const SOURCE_DIR = path.join(HERE, "sources");
const ASSET_DIR = path.join(REPO, "assets");
const WIDTH = 1376;
const HEIGHT = 768;

const JOBS = [
  ["hero-workflow.html", "hero-workflow.jpg"],
  ["polish-before-after.html", "polish-before-after.jpg"],
  ["safeguards-overview.html", "safeguards-overview.jpg"],
];

function chromePath() {
  const candidates = [
    process.env.CHROME_PATH,
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
  ].filter(Boolean);
  return candidates.find((p) => existsSync(p));
}

function ffmpegPath() {
  const candidates = [process.env.FFMPEG_PATH, "/usr/bin/ffmpeg", "/usr/local/bin/ffmpeg"].filter(Boolean);
  return candidates.find((p) => existsSync(p));
}

function spawnChrome(bin, port, profile) {
  return spawn(
    bin,
    [
      "--headless=new",
      "--no-sandbox",
      "--disable-gpu",
      "--disable-dev-shm-usage",
      "--hide-scrollbars",
      `--remote-debugging-port=${port}`,
      `--user-data-dir=${profile}`,
      "--no-first-run",
      "--no-default-browser-check",
      `--window-size=${WIDTH},${HEIGHT}`,
      "about:blank",
    ],
    { stdio: "ignore" }
  );
}

async function waitCdp(port) {
  for (let i = 0; i < 80; i++) {
    try {
      const res = await fetch(`http://127.0.0.1:${port}/json/list`);
      if (res.ok) {
        const pages = await res.json();
        const page = pages.find((t) => t.type === "page" && t.webSocketDebuggerUrl);
        if (page) return page.webSocketDebuggerUrl;
      }
    } catch {
      /* chrome still booting */
    }
    await new Promise((r) => setTimeout(r, 150));
  }
  throw new Error("Chrome DevTools did not start");
}

function cdp(wsUrl) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(wsUrl);
    let id = 0;
    const pending = new Map();
    ws.onopen = () =>
      resolve({
        send(method, params = {}) {
          return new Promise((ok, fail) => {
            const call = ++id;
            pending.set(call, { ok, fail });
            ws.send(JSON.stringify({ id: call, method, params }));
          });
        },
        close() {
          ws.close();
        },
      });
    ws.onerror = reject;
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (!data.id || !pending.has(data.id)) return;
      const { ok, fail } = pending.get(data.id);
      pending.delete(data.id);
      if (data.error) fail(new Error(JSON.stringify(data.error)));
      else ok(data.result);
    };
  });
}

function run(bin, args) {
  return new Promise((resolve, reject) => {
    const child = spawn(bin, args, { stdio: ["ignore", "pipe", "pipe"] });
    let err = "";
    child.stderr.on("data", (buf) => {
      err += buf.toString();
    });
    child.on("exit", (code) => {
      if (code === 0) resolve();
      else reject(new Error(`${bin} exited ${code}\n${err}`));
    });
  });
}

const chromeBin = chromePath();
const ffmpegBin = ffmpegPath();
if (!chromeBin || !ffmpegBin) {
  console.error("Need google-chrome and ffmpeg on PATH.");
  process.exit(1);
}

const port = 9200 + Math.floor(Math.random() * 500);
const profile = path.join("/tmp", `kit-images-${process.pid}`);
await mkdir(profile, { recursive: true });
const chrome = spawnChrome(chromeBin, port, profile);

try {
  const client = await cdp(await waitCdp(port));
  await client.send("Page.enable");
  await client.send("Emulation.setDeviceMetricsOverride", {
    width: WIDTH,
    height: HEIGHT,
    deviceScaleFactor: 2,
    mobile: false,
  });
  for (const [htmlName, jpgName] of JOBS) {
    const htmlPath = path.join(SOURCE_DIR, htmlName);
    const url = "file://" + htmlPath;
    await client.send("Page.navigate", { url });
    await new Promise((r) => setTimeout(r, 350));
    const shot = await client.send("Page.captureScreenshot", { format: "png", fromSurface: true });
    const pngPath = path.join(profile, jpgName.replace(/\.jpg$/, ".png"));
    await writeFile(pngPath, Buffer.from(shot.data, "base64"));
    const outPath = path.join(ASSET_DIR, jpgName);
    await run(ffmpegBin, [
      "-y",
      "-i",
      pngPath,
      "-vf",
      `scale=${WIDTH}:${HEIGHT}:flags=lanczos`,
      "-q:v",
      "3",
      outPath,
    ]);
    const bytes = (await readFile(outPath)).length;
    console.log(`${jpgName} ${bytes} bytes`);
  }
  client.close();
} finally {
  chrome.kill("SIGKILL");
}
