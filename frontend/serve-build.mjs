// Serve the production build the way Vercel does, for testing without spending a
// deployment: static files from the build output, every unknown path falling back
// to index.html so client-side routes survive a hard load.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";

const root = process.argv[2] || "dist";
const port = Number(process.argv[3] || 4173);

const types = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".webp": "image/webp",
  ".ico": "image/x-icon",
  ".woff2": "font/woff2",
};

http
  .createServer((req, res) => {
    const url = decodeURIComponent((req.url || "/").split("?")[0]);
    let file = path.join(root, url);
    if (url.endsWith("/")) file = path.join(file, "index.html");
    if (!fs.existsSync(file) || fs.statSync(file).isDirectory()) {
      const looksLikeAsset = /\.[a-z0-9]+$/i.test(url);
      if (looksLikeAsset) {
        res.writeHead(404, { "content-type": "text/plain" });
        res.end("not found");
        return;
      }
      file = path.join(root, "index.html");
    }
    const body = fs.readFileSync(file);
    res.writeHead(200, {
      "content-type": types[path.extname(file)] || "application/octet-stream",
      "cache-control": "no-store",
    });
    res.end(body);
  })
  .listen(port, () => console.log(`serving ${root} on http://localhost:${port}`));
