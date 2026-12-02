#!/usr/bin/env node
/**
 * Build the launch demo from real script output.
 *
 *   node dev/media/render_demo.mjs
 *
 * Writes:
 *   assets/demo/last-mile-demo.mp4          higher-quality 16:9
 *   assets/demo/last-mile-demo.gif          README embed
 *   assets/demo/last-mile-demo-square.mp4   1:1 cut for Xiaohongshu
 *
 * Headless Chrome + ffmpeg only. Not part of any skill package.
 */
import { spawn } from "node:child_process";
import { mkdir, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { existsSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, "../..");
const OUT_DIR = path.join(REPO, "assets", "demo");
const RULER = path.join(REPO, "skills", "polish-my-product", "scripts", "dom-ruler-audit.js");
const RELAY = path.join(REPO, "skills", "another-guy", "scripts", "read_session.py");
const PREFLIGHT = path.join(REPO, "skills", "create-pull-request", "scripts", "rebase_preflight.sh");
const BEFORE = path.join(REPO, "examples", "quickstart", "inbox-before.html");
const AFTER = path.join(REPO, "examples", "quickstart", "inbox-after.html");

function bin(name, candidates) {
  const found = [process.env[name], ...candidates].filter(Boolean).find((p) => existsSync(p));
  if (!found) throw new Error(`Missing ${name}`);
  return found;
}

const CHROME = bin("CHROME_PATH", ["/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium"]);
const FFMPEG = bin("FFMPEG_PATH", ["/usr/bin/ffmpeg", "/usr/local/bin/ffmpeg"]);

function run(cmd, args, opts = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn(cmd, args, { ...opts, stdio: ["ignore", "pipe", "pipe"] });
    let stdout = "";
    let stderr = "";
    child.stdout.on("data", (b) => {
      stdout += b.toString();
    });
    child.stderr.on("data", (b) => {
      stderr += b.toString();
    });
    child.on("error", reject);
    child.on("exit", (code) => {
      if (code === 0) resolve({ stdout, stderr });
      else reject(new Error(`${cmd} ${args.join(" ")} exited ${code}\n${stdout}\n${stderr}`));
    });
  });
}

function spawnChrome(port, profile) {
  return spawn(
    CHROME,
    [
      "--headless=new",
      "--no-sandbox",
      "--disable-gpu",
      "--disable-dev-shm-usage",
      "--hide-scrollbars",
      "--force-device-scale-factor=1",
      `--remote-debugging-port=${port}`,
      `--user-data-dir=${profile}`,
      "--no-first-run",
      "--no-default-browser-check",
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
      /* booting */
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

async function withChrome(fn) {
  const port = 9300 + Math.floor(Math.random() * 400);
  const profile = await mkdtemp(path.join(os.tmpdir(), "kit-demo-"));
  const chrome = spawnChrome(port, profile);
  try {
    const client = await cdp(await waitCdp(port));
    await client.send("Page.enable");
    await client.send("Runtime.enable");
    return await fn(client);
  } finally {
    chrome.kill("SIGKILL");
    await new Promise((r) => setTimeout(r, 250));
    await rm(profile, { recursive: true, force: true }).catch((err) => {
      console.warn("profile cleanup:", err.message);
    });
  }
}

async function evalJson(client, expression) {
  const res = await client.send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
  if (res.exceptionDetails) throw new Error(JSON.stringify(res.exceptionDetails));
  return res.result.value;
}

async function shootPage(client, filePath, width, height) {
  await client.send("Emulation.setDeviceMetricsOverride", {
    width,
    height,
    deviceScaleFactor: 2,
    mobile: true,
  });
  await client.send("Page.navigate", { url: "file://" + filePath });
  await new Promise((r) => setTimeout(r, 400));
  const ruler = await readFile(RULER, "utf8");
  const report = await evalJson(client, ruler);
  const shot = await client.send("Page.captureScreenshot", { format: "png", fromSurface: true });
  return { report, png: shot.data };
}

function excerpt(report) {
  return {
    pass: report.pass,
    blockingFailureCount: report.blockingFailureCount,
    overflowReason: report.overflowReason,
    viewport: {
      width: report.viewport.width,
      scrollWidth: report.viewport.scrollWidth,
      hasHorizontalOverflow: report.viewport.hasHorizontalOverflow,
    },
    summary: report.summary,
    verticalIconAxes: (report.verticalIconAxes || []).map((a) => ({
      container: a.container,
      deltaPx: a.deltaPx,
    })),
    nonConcentricRadii: report.nonConcentricRadii || [],
    overflowingElements: (report.overflowingElements || []).map((e) => ({
      selector: e.selector,
      causes: e.causes,
      minWidth: e.minWidth,
    })),
  };
}

async function captureRuler(client) {
  const before = await shootPage(client, BEFORE, 390, 844);
  const after = await shootPage(client, AFTER, 390, 844);
  if (before.report.pass !== false) throw new Error("before page unexpectedly passed");
  if (after.report.pass !== true) throw new Error("after page unexpectedly failed: " + JSON.stringify(after.report));
  const axis = before.report.verticalIconAxes?.[0];
  const radii = before.report.nonConcentricRadii?.[0];
  const overflow = before.report.overflowingElements?.[0];
  if (!axis || axis.deltaPx !== 4) throw new Error("expected 4px icon drift");
  if (!radii || radii.outerR !== 12 || radii.expectedOuterR !== 25) throw new Error("expected 12 vs 25 radii");
  if (!overflow || !overflow.causes.some((c) => c.includes("min-width"))) throw new Error("expected min-width overflow");
  return {
    before: { png: before.png, report: excerpt(before.report) },
    after: { png: after.png, report: excerpt(after.report) },
  };
}

async function captureRelay() {
  const dir = await mkdtemp(path.join(os.tmpdir(), "kit-relay-"));
  await run("git", ["init", "-b", "feat-inbox", dir]);
  await run("git", ["-C", dir, "config", "user.email", "dev@example.com"]);
  await run("git", ["-C", dir, "config", "user.name", "Demo"]);
  await writeFile(path.join(dir, "README.md"), "sample inbox\n", "utf8");
  const packet = [
    "# Another-Guy Relay Packet",
    "",
    "- Goal: fix the sample inbox (4px icon drift, radii, 390px overflow).",
    "- Next: open inbox-after.html and re-run the DOM ruler.",
    "",
  ].join("\n");
  const input = path.join(path.dirname(dir), "relay-packet.md");
  await writeFile(input, packet, "utf8");
  await run("git", ["-C", dir, "add", "README.md"]);
  await run("git", ["-C", dir, "commit", "-m", "chore: sample inbox"]);
  const written = await run("python3", ["-B", RELAY, "write-relay", "--repo", dir, "--input-file", input]);
  const payload = JSON.parse(written.stdout);
  const porcelain = await run("git", ["-C", dir, "status", "--porcelain"]);
  const short = await run("git", ["-C", dir, "status", "-sb"]);
  const counted = await run("git", ["-C", dir, "status", "--porcelain"]);
  if (porcelain.stdout.trim() !== "") throw new Error("relay left the worktree dirty: " + porcelain.stdout);
  if (!String(payload.path).includes(`${path.sep}.git${path.sep}another-guy${path.sep}branches${path.sep}`)) {
    throw new Error("relay path is not branch-isolated: " + payload.path);
  }
  const rel = payload.path.slice(payload.path.indexOf(".git/another-guy/"));
  const lines = [
    "$ python3 -B $SKILL_DIR/scripts/read_session.py write-relay \\",
    "    --repo . --input-file relay.md",
    JSON.stringify({ branch: payload.branch, path: rel, bytes: payload.bytes }, null, 2),
    "$ git status --porcelain | wc -l",
    String(counted.stdout.trim() === "" ? "0" : counted.stdout.trim()),
    "$ git status -sb",
    short.stdout.trim(),
  ];
  await rm(dir, { recursive: true, force: true });
  await rm(input, { force: true });
  return { lines, path: rel, branch: payload.branch };
}

async function capturePreflight() {
  const root = await mkdtemp(path.join(os.tmpdir(), "kit-preflight-"));
  const origin = path.join(root, "origin.git");
  const work = path.join(root, "work");
  await run("git", ["init", "--bare", origin]);
  await run("git", ["clone", origin, work]);
  await run("git", ["-C", work, "config", "user.email", "dev@example.com"]);
  await run("git", ["-C", work, "config", "user.name", "Demo"]);
  await run("git", ["-C", work, "checkout", "-b", "main"]);
  const file = path.join(work, "inbox.html");
  await writeFile(file, "line1\n", "utf8");
  await run("git", ["-C", work, "add", "inbox.html"]);
  await run("git", ["-C", work, "commit", "-m", "chore: init inbox"]);
  await run("git", ["-C", work, "push", "-u", "origin", "main"]);
  await run("git", ["-C", work, "checkout", "-b", "feat/inbox"]);
  await writeFile(file, "feature change\n", "utf8");
  await run("git", ["-C", work, "commit", "-am", "feat: align inbox icons"]);
  const head = (await run("git", ["-C", work, "rev-parse", "HEAD"])).stdout.trim();
  await run("git", ["-C", work, "checkout", "main"]);
  await writeFile(file, "main change\n", "utf8");
  await run("git", ["-C", work, "commit", "-am", "fix: main inbox copy"]);
  await run("git", ["-C", work, "push", "origin", "main"]);
  await run("git", ["-C", work, "checkout", "feat/inbox"]);
  const result = await new Promise((resolve) => {
    const child = spawn("bash", [PREFLIGHT, work, "origin", "origin/main"], { stdio: ["ignore", "pipe", "pipe"] });
    let stdout = "";
    let stderr = "";
    child.stdout.on("data", (b) => {
      stdout += b.toString();
    });
    child.stderr.on("data", (b) => {
      stderr += b.toString();
    });
    child.on("exit", (code) => resolve({ code, stdout, stderr }));
  });
  if (result.code !== 2) throw new Error("preflight did not report conflicts:\n" + result.stdout + result.stderr);
  if (!result.stdout.includes("Status: conflicts detected")) throw new Error("missing conflict status");
  if (!result.stdout.includes("Current branch untouched")) throw new Error("missing untouched confirmation");
  const after = (await run("git", ["-C", work, "rev-parse", "HEAD"])).stdout.trim();
  if (after !== head) throw new Error("preflight moved HEAD");
  const keep = result.stdout
    .split("\n")
    .map((line) => line.replace(work, ".").replace(origin, "origin.git"))
    .filter((line) => line.trim() !== "");
  await rm(root, { recursive: true, force: true });
  return { lines: ["$ bash $SKILL_DIR/scripts/rebase_preflight.sh . origin origin/main", ...keep] };
}

function playerHtml(data) {
  const payload = JSON.stringify(data).replace(/</g, "\\u003c");
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  :root { --bg:#f3f1eb; --ink:#1c1917; --muted:#78716c; --line:#e6e2da; --card:#fff; }
  * { box-sizing: border-box; }
  html, body { margin: 0; width: 100%; height: 100%; overflow: hidden; background: var(--bg); color: var(--ink); }
  body { font-family: Inter, "Segoe UI", sans-serif; }
  .frame { height: 100%; display: flex; flex-direction: column; padding: 42px 52px 28px; }
  #view { flex: 1; display: flex; flex-direction: column; justify-content: center; min-height: 0; }
  body.square .frame { padding: 28px 32px 18px; }
  .top { display: flex; justify-content: space-between; align-items: baseline; gap: 16px; }
  .brand { font-weight: 760; letter-spacing: -0.04em; font-size: 22px; }
  .kicker { color: var(--muted); font-size: 16px; letter-spacing: -0.02em; }
  h1 { font-size: 64px; line-height: 0.98; letter-spacing: -0.05em; margin: 18px 0 10px; font-weight: 760; }
  body.square h1 { font-size: 58px; }
  .sub { font-size: 24px; color: var(--muted); margin: 0 0 22px; letter-spacing: -0.03em; }
  .chips { display: flex; flex-wrap: wrap; gap: 10px; }
  .chip { background: #fff; border: 1px solid var(--line); border-radius: 999px; padding: 8px 14px; font-weight: 680; letter-spacing: -0.03em; font-size: 16px; }
  .stage { flex: 1; display: grid; grid-template-columns: 340px 1fr; gap: 36px; align-items: center; min-height: 0; }
  body.square .stage { grid-template-columns: 1fr; grid-template-rows: auto 1fr; gap: 18px; align-items: stretch; }
  .phone {
    width: 300px; height: 620px; margin: 0 auto; background: #fff; border: 1px solid var(--line);
    border-radius: 36px; padding: 12px; box-shadow: 0 18px 40px rgba(28,25,23,0.06); overflow: hidden;
  }
  body.square .phone { width: 168px; height: 248px; padding: 8px; border-radius: 28px; }
  .phone img { width: 100%; height: 100%; object-fit: cover; object-position: top left; border-radius: 26px; background: #f4f3ef; }
  .panel { background: var(--card); border: 1px solid var(--line); border-radius: 28px; padding: 28px 30px; min-height: 0; }
  h2 { margin: 0 0 8px; font-size: 34px; letter-spacing: -0.045em; }
  body.square h2 { font-size: 28px; }
  .badge { display: inline-flex; border-radius: 999px; padding: 6px 12px; font-weight: 760; letter-spacing: -0.03em; margin: 8px 0 14px; }
  .fail { background: #f6d0c6; color: #9a3412; }
  .ok { background: #d7e7d3; color: #3f6212; }
  ul { margin: 0; padding: 0; list-style: none; display: flex; flex-direction: column; gap: 8px; }
  li { font-size: 20px; letter-spacing: -0.03em; }
  body.square li { font-size: 18px; }
  li code, .mono { font-family: "JetBrains Mono", ui-monospace, monospace; font-size: 0.86em; }
  pre {
    margin: 14px 0 0; background: #1c1917; color: #f5f5f4; border-radius: 16px; padding: 16px 18px;
    font-family: "JetBrains Mono", ui-monospace, monospace; font-size: 14px; line-height: 1.45;
    white-space: pre-wrap; word-break: break-word;
  }
  body.square pre { font-size: 12.5px; line-height: 1.35; margin-top: 10px; padding: 12px 14px; }
  body.square .panel { padding: 16px 18px; }
  body.square li { font-size: 16px; }
  body.square .badge { margin: 4px 0 8px; }
  .prompt { color: #b7d7b4; }
  .muted { color: #a8a29e; }
  .endcmd { font-family: "JetBrains Mono", ui-monospace, monospace; font-size: 22px; background: #1c1917; color: #f5f5f4; border-radius: 16px; padding: 16px 18px; margin-top: 18px; }
  body.square .endcmd { font-size: 18px; }
  .note { margin-top: 16px; color: var(--muted); font-size: 18px; max-width: 920px; }
  .bar { height: 6px; background: #e7e5e4; border-radius: 999px; margin-top: 16px; overflow: hidden; }
  .bar > span { display: block; height: 100%; background: #1c1917; border-radius: 999px; }
  .hide { display: none !important; }
</style>
</head>
<body>
  <div class="frame">
    <div class="top"><div class="brand">The Last-Mile Shipping Kit</div><div class="kicker" id="kicker"></div></div>
    <div id="view"></div>
    <div class="bar"><span id="prog"></span></div>
  </div>
  <script>
    const DATA = ${payload};
    const steps = DATA.steps;
    function esc(s){ return String(s).replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c])); }
    function term(lines, n){
      return lines.slice(0, n).map(line => {
        if (line.startsWith('$ ')) return '<span class="prompt">' + esc(line) + '</span>';
        return esc(line);
      }).join('\\n');
    }
    function bullets(items, n){
      return '<ul>' + items.slice(0, n).map(t => '<li>' + t + '</li>').join('') + '</ul>';
    }
    window.renderStep = function(i){
      const step = steps[i];
      document.body.classList.toggle('square', DATA.layout === 'square');
      document.body.classList.toggle('wide', DATA.layout !== 'square');
      document.getElementById('kicker').textContent = step.kicker || '';
      document.getElementById('prog').style.width = ((i + 1) / steps.length * 100) + '%';
      const view = document.getElementById('view');
      if (step.scene === 'title') {
        const title = DATA.layout === 'square'
          ? '最后一公里交付套件'
          : 'Five skills for the last 20%.';
        const sub = DATA.layout === 'square'
          ? 'The Last-Mile Shipping Kit'
          : '交接、光学打磨、路人审计、安全 PR、原子合入。';
        view.innerHTML = '<h1>' + esc(title) + '</h1><p class="sub">' + esc(sub) + '</p><div class="chips">'
          + DATA.skills.map(s => '<span class="chip">' + esc(s) + '</span>').join('') + '</div>';
        return;
      }
      if (step.scene === 'ruler') {
        const shot = step.which === 'before' ? DATA.beforePng : DATA.afterPng;
        const badge = step.which === 'before' ? '<span class="badge fail">pass: false</span>' : '<span class="badge ok">pass: true</span>';
        view.innerHTML = '<div class="stage"><div class="phone"><img alt="" src="data:image/png;base64,' + shot + '"></div><div class="panel"><div class="kicker">polish-my-product · dom-ruler-audit.js</div><h2>' + esc(step.heading) + '</h2>' + badge + bullets(step.items, step.lines) + '<pre>' + esc(step.jsonShown) + '</pre></div></div>';
        return;
      }
      if (step.scene === 'term') {
        view.innerHTML = '<div class="panel"><div class="kicker">' + esc(step.skill) + '</div><h2>' + esc(step.heading) + '</h2><pre>' + term(step.termLines, step.lines) + '</pre></div>';
        return;
      }
      view.innerHTML = '<h1>' + (DATA.layout === 'square' ? '装上，然后问一句' : 'Install, then ask.') + '</h1>'
        + '<div class="endcmd">npx skills add T4HD3R/skills -g -y</div>'
        + '<p class="note">Scripts: another-guy, polish-my-product, create-pull-request. Process only: johndoe-audit, ship-it. Codex .jsonl.zst needs zstd or Python 3.14.</p>';
    };
  </script>
</body>
</html>`;
}

function buildSteps(ruler, relay, preflight, version) {
  const b = ruler.before.report;
  const a = ruler.after.report;
  const axis = b.verticalIconAxes[0].deltaPx;
  const radii = b.nonConcentricRadii[0];
  const overflow = b.overflowingElements[0];
  const beforeItems = [
    `<code>pass: false</code> at ${b.viewport.width}px`,
    `Icon axis <code>${axis}px</code> on <code>${escLite(b.verticalIconAxes[0].container)}</code>`,
    `Radii <code>${radii.outerR}px</code>, expected <code>${radii.expectedOuterR}px</code>`,
    `Overflow <code>${escLite(overflow.causes[0])}</code>`,
  ];
  const afterItems = [
    `<code>pass: true</code>`,
    `Blocking failures <code>0</code>`,
    `scrollWidth <code>${a.viewport.scrollWidth}</code> equals the ${a.viewport.width}px viewport`,
  ];
  const beforeJson = JSON.stringify(
    {
      pass: b.pass,
      viewport: b.viewport,
      summary: {
        verticalIconAxisMismatchCount: b.summary.verticalIconAxisMismatchCount,
        nonConcentricRadiiCount: b.summary.nonConcentricRadiiCount,
        horizontalOverflowCount: b.summary.horizontalOverflowCount,
      },
    },
    null,
    2
  );
  const afterJson = JSON.stringify({ pass: a.pass, summary: a.summary, overflowReason: a.overflowReason }, null, 2);
  const relayLines = relay.lines;
  const preLines = preflight.lines;
  return [
    { scene: "title", kicker: `v${version}`, hold: 4.0 },
    { scene: "ruler", which: "before", heading: "DOM ruler, before", kicker: "examples/quickstart/inbox-before.html", items: beforeItems, lines: 2, jsonShown: beforeJson, hold: 3.2 },
    { scene: "ruler", which: "before", heading: "DOM ruler, before", kicker: "examples/quickstart/inbox-before.html", items: beforeItems, lines: 4, jsonShown: beforeJson, hold: 3.6 },
    { scene: "ruler", which: "after", heading: "DOM ruler, after", kicker: "examples/quickstart/inbox-after.html", items: afterItems, lines: 1, jsonShown: afterJson, hold: 2.4 },
    { scene: "ruler", which: "after", heading: "DOM ruler, after", kicker: "examples/quickstart/inbox-after.html", items: afterItems, lines: 3, jsonShown: afterJson, hold: 3.2 },
    { scene: "term", skill: "another-guy · read_session.py write-relay", heading: "Branch relay, git status clean", kicker: relay.path, termLines: relayLines, lines: 3, hold: 3.0 },
    { scene: "term", skill: "another-guy · read_session.py write-relay", heading: "Branch relay, git status clean", kicker: relay.path, termLines: relayLines, lines: relayLines.length, hold: 3.6 },
    { scene: "term", skill: "create-pull-request · rebase_preflight.sh", heading: "Conflict caught, branch untouched", kicker: "exit 2", termLines: preLines, lines: 6, hold: 3.2 },
    { scene: "term", skill: "create-pull-request · rebase_preflight.sh", heading: "Conflict caught, branch untouched", kicker: "exit 2", termLines: preLines, lines: preLines.length, hold: 4.0 },
    { scene: "end", kicker: "Codex · Claude Code · npx skills", hold: 4.2 },
  ];
}

function escLite(s) {
  return String(s).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
}

async function captureFrames(client, htmlPath, layout, steps, dir) {
  const size = layout === "square" ? { width: 1080, height: 1080 } : { width: 1600, height: 900 };
  await client.send("Emulation.setDeviceMetricsOverride", {
    width: size.width,
    height: size.height,
    deviceScaleFactor: 1,
    mobile: false,
  });
  await client.send("Page.navigate", { url: "file://" + htmlPath });
  await new Promise((r) => setTimeout(r, 300));
  const frames = [];
  for (let i = 0; i < steps.length; i++) {
    await evalJson(client, `window.renderStep(${i})`);
    await new Promise((r) => setTimeout(r, 40));
    const shot = await client.send("Page.captureScreenshot", { format: "png", fromSurface: true });
    const file = path.join(dir, `${layout}-${String(i).padStart(2, "0")}.png`);
    await writeFile(file, Buffer.from(shot.data, "base64"));
    frames.push({ file, hold: steps[i].hold });
  }
  return frames;
}

async function encodeMp4(frames, outPath) {
  const list = frames
    .map((f) => `file '${f.file}'\nduration ${f.hold.toFixed(3)}`)
    .concat([`file '${frames[frames.length - 1].file}'`])
    .join("\n");
  const listPath = outPath + ".txt";
  await writeFile(listPath, list + "\n", "utf8");
  await run(FFMPEG, [
    "-y",
    "-f",
    "concat",
    "-safe",
    "0",
    "-i",
    listPath,
    "-vf",
    "fps=30,format=yuv420p",
    "-c:v",
    "libx264",
    "-crf",
    "18",
    "-preset",
    "medium",
    "-movflags",
    "+faststart",
    outPath,
  ]);
  await rm(listPath, { force: true });
}

async function encodeGif(mp4, gifPath) {
  const palette = gifPath + ".palette.png";
  await run(FFMPEG, [
    "-y",
    "-i",
    mp4,
    "-vf",
    "fps=8,scale=840:-2:flags=lanczos,palettegen=max_colors=80:stats_mode=diff",
    palette,
  ]);
  await run(FFMPEG, [
    "-y",
    "-i",
    mp4,
    "-i",
    palette,
    "-lavfi",
    "fps=8,scale=840:-2:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=3",
    gifPath,
  ]);
  await rm(palette, { force: true });
}

const work = await mkdtemp(path.join(os.tmpdir(), "kit-demo-work-"));
try {
  console.log("Running DOM ruler, relay, and rebase preflight...");
  const { ruler, relay, preflight } = await withChrome(async (client) => {
    const rulerResult = await captureRuler(client);
    const relayResult = await captureRelay();
    const preflightResult = await capturePreflight();
    return { ruler: rulerResult, relay: relayResult, preflight: preflightResult };
  });
  const version = JSON.parse(await readFile(path.join(REPO, "plugin.json"), "utf8")).version;
  const steps = buildSteps(ruler, relay, preflight, version);
  const duration = steps.reduce((sum, step) => sum + step.hold, 0);
  console.log(`Storyboard ${steps.length} frames, ${duration.toFixed(1)}s`);
  console.log("Relay path:", relay.path);
  console.log("Preflight head:", preflight.lines.slice(0, 4).join(" | "));

  await mkdir(OUT_DIR, { recursive: true });
  const wideHtml = path.join(work, "wide.html");
  const squareHtml = path.join(work, "square.html");
  await writeFile(
    wideHtml,
    playerHtml({
      layout: "wide",
      skills: ["another-guy", "polish-my-product", "johndoe-audit", "create-pull-request", "ship-it"],
      beforePng: ruler.before.png,
      afterPng: ruler.after.png,
      steps,
    }),
    "utf8"
  );
  await writeFile(
    squareHtml,
    playerHtml({
      layout: "square",
      skills: ["another-guy", "polish-my-product", "johndoe-audit", "create-pull-request", "ship-it"],
      beforePng: ruler.before.png,
      afterPng: ruler.after.png,
      steps,
    }),
    "utf8"
  );

  await withChrome(async (client) => {
    const wideFrames = await captureFrames(client, wideHtml, "wide", steps, work);
    const squareFrames = await captureFrames(client, squareHtml, "square", steps, work);
    const mp4 = path.join(OUT_DIR, "last-mile-demo.mp4");
    const gif = path.join(OUT_DIR, "last-mile-demo.gif");
    const square = path.join(OUT_DIR, "last-mile-demo-square.mp4");
    await encodeMp4(wideFrames, mp4);
    await encodeGif(mp4, gif);
    await encodeMp4(squareFrames, square);
  });

  for (const name of ["last-mile-demo.mp4", "last-mile-demo.gif", "last-mile-demo-square.mp4"]) {
    const file = path.join(OUT_DIR, name);
    const size = (await readFile(file)).length;
    console.log(`${name} ${(size / 1024 / 1024).toFixed(2)} MB`);
    if (name.endsWith(".gif") && size > 8 * 1024 * 1024) {
      throw new Error("GIF exceeds 8MB");
    }
  }
} finally {
  await rm(work, { recursive: true, force: true });
}
