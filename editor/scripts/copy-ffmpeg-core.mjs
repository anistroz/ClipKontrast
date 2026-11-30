// ClipKontrast Studio: ffmpeg.wasm's core (used for files the browser can't decode itself: MKV, HEVC, ProRes...)
// is shipped with the app under /studio/ffmpeg/, so it works offline instead of downloading 31 MB from a CDN.
import { readdirSync, mkdirSync, copyFileSync, existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const store = join(root, "node_modules", ".pnpm");
const dir = readdirSync(store).find((d) => d.startsWith("@ffmpeg+core@"));
if (!dir) { console.error("ffmpeg core not installed (pnpm install)"); process.exit(1); }
const src = join(store, dir, "node_modules", "@ffmpeg", "core", "dist", "esm");
const out = join(root, "apps", "web", "public", "ffmpeg");
mkdirSync(out, { recursive: true });
for (const f of ["ffmpeg-core.js", "ffmpeg-core.wasm"]) {
  if (!existsSync(join(src, f))) { console.error("missing", f); process.exit(1); }
  copyFileSync(join(src, f), join(out, f));
}
console.log("ffmpeg core copied to apps/web/public/ffmpeg");
