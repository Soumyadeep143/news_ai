// Serve the production build the way Vercel does, for testing without spending a
// deployment: static files from the build output, /api proxied to the API exactly as
// vercel.json rewrites it, and every other unknown path falling back to index.html so
// client-side routes survive a hard load.
//
// The /api proxy is not a convenience. In production the frontend calls the API on its
// own origin and Vercel rewrites the request, so a local server that answers /api with
// a 404 tests something the deployed build never does.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import https from "node:https";

const root = process.argv[2] || "dist";
const port = Number(process.argv[3] || 4173);
const apiOrigin = process.env.API_ORIGIN || "https://signal-news-api-7sjp.onrender.com";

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

function proxy(req, res, url) {
  const target = new URL(apiOrigin);
  // The transport follows the API's own origin. It used to be hardcoded to https on
  // 443, which meant a local API was silently unreachable and the proxy looked fine.
  const secure = target.protocol !== "http:";
  const upstream = (secure ? https : http).request(
    {
      hostname: target.hostname,
      port: target.port || (secure ? 443 : 80),
      path: url,
      method: req.method,
      headers: { ...req.headers, host: target.hostname },
      timeout: 60000,
    },
    (response) => {
      res.writeHead(response.statusCode || 502, {
        ...response.headers,
        "access-control-allow-origin": "*",
      });
      response.pipe(res);
    },
  );
  upstream.on("timeout", () => {
    upstream.destroy();
    res.writeHead(504, { "content-type": "application/json" });
    res.end(JSON.stringify({ detail: "the API did not answer in time" }));
  });
  upstream.on("error", (error) => {
    res.writeHead(502, { "content-type": "application/json" });
    res.end(JSON.stringify({ detail: `proxy failed: ${error.message}` }));
  });
  req.pipe(upstream);
}

http
  .createServer((req, res) => {
    const raw = req.url || "/";
    const url = decodeURIComponent(raw.split("?")[0]);
    if (url.startsWith("/api/")) {
      proxy(req, res, raw);
      return;
    }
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
  .listen(port, () => console.log(`serving ${root} on http://localhost:${port}, /api -> ${apiOrigin}`));
