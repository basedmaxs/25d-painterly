import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";
import { chromium } from "playwright";

const args = Object.fromEntries(
  process.argv.slice(2).reduce((acc, cur, i, arr) => {
    if (cur.startsWith("--")) {
      acc.push([cur.slice(2), arr[i + 1] && !arr[i + 1].startsWith("--") ? arr[i + 1] : true]);
    }
    return acc;
  }, [])
);

const manifestPath = path.resolve(args.manifest || "../build/yaw_manifest.json");
const outRoot = path.resolve(args.out || "../build/chars");
const bridgeDir = path.dirname(fileURLToPath(import.meta.url));
const bundlePath = path.join(bridgeDir, "bundle.js");

if (!fs.existsSync(manifestPath)) {
  console.error(`Manifest tidak ditemukan: ${manifestPath}`);
  process.exit(1);
}

const entryPath = path.join(bridgeDir, "entry.ts");
if (!fs.existsSync(bundlePath) || fs.statSync(entryPath).mtimeMs > fs.statSync(bundlePath).mtimeMs) {
  console.log("[cast2d_bridge] Membundle entry.ts -> bundle.js ...");
  execFileSync("npx", ["esbuild", entryPath, "--bundle", `--outfile=${bundlePath}`, "--format=iife"], {
    cwd: bridgeDir,
    stdio: "inherit",
  });
}

const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
const bundleCode = fs.readFileSync(bundlePath, "utf8");

const browser = await chromium.launch({ headless: true, args: ["--no-sandbox"] });
const page = await browser.newPage();
await page.setContent("<!doctype html><html><body></body></html>");
await page.addScriptTag({ content: bundleCode });

for (const charEntry of manifest.characters) {
  const charDir = path.join(outRoot, charEntry.id);
  fs.mkdirSync(charDir, { recursive: true });
  const motionLog = {};

  const frames = charEntry.frames;
  console.log(`[cast2d_bridge] Merender karakter "${charEntry.id}" (${frames.length} frame)...`);

  for (let i = 0; i < frames.length; i++) {
    const f = frames[i];
    const res = await page.evaluate(
      ([spec, input]) => window.renderCharacterFrame(spec, input),
      [charEntry.spec, f]
    );
    const pngBase64 = res.dataUrl.split(",")[1];
    const fileName = `frame_${String(f.frame).padStart(4, "0")}.png`;
    fs.writeFileSync(path.join(charDir, fileName), Buffer.from(pngBase64, "base64"));
    motionLog[f.frame] = res.motion;

    if ((i + 1) % 150 === 0 || i + 1 === frames.length) {
      const pct = (((i + 1) / frames.length) * 100).toFixed(1);
      console.log(`  -> ${charEntry.id}: ${i + 1}/${frames.length} (${pct}%)`);
    }
  }
  fs.writeFileSync(path.join(charDir, "motion.json"), JSON.stringify(motionLog, null, 2));
}

await browser.close();
console.log("[cast2d_bridge] Semua karakter selesai dirender ke:", outRoot);
