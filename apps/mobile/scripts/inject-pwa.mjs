import fs from "node:fs";
import path from "node:path";

const distDir = path.resolve(process.cwd(), "dist");
const indexPath = path.join(distDir, "index.html");
const manifestPath = path.join(distDir, "manifest.json");
const swPath = path.join(distDir, "sw.js");

if (!fs.existsSync(indexPath)) {
  throw new Error(`Missing exported web HTML at ${indexPath}`);
}
if (!fs.existsSync(manifestPath) || !fs.existsSync(swPath)) {
  throw new Error("PWA assets manifest.json or sw.js missing from dist/");
}

let html = fs.readFileSync(indexPath, "utf-8");

const headTags = [
  '<link rel="manifest" href="/manifest.json" />',
  '<link rel="apple-touch-icon" href="/icon-192.png" />',
  '<meta name="apple-mobile-web-app-capable" content="yes" />',
  '<meta name="apple-mobile-web-app-status-bar-style" content="black" />',
];

for (const tag of headTags) {
  if (!html.includes(tag)) {
    html = html.replace("</head>", `  ${tag}\n</head>`);
  }
}

const swSnippet =
  "<script>if('serviceWorker' in navigator){window.addEventListener('load',function(){navigator.serviceWorker.register('/sw.js').catch(function(){});});}</script>";

if (!html.includes("serviceWorker.register('/sw.js')")) {
  html = html.replace("</body>", `  ${swSnippet}\n</body>`);
}

fs.writeFileSync(indexPath, html, "utf-8");
console.log("Injected PWA manifest and service worker tags into dist/index.html");
