import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, extname, join } from "node:path";

const textFiles = [
  "index.html",
  "style.css",
  "code-data.js",
  "script.js",
  ".openai/hosting.json",
];

const binaryFiles = [
  "alpacaScreen.png",
  "apple.png",
  "data.png",
  "orders.png",
  "stocks.png",
  "assets/favicons/apple-touch-icon.png",
  "assets/favicons/favicon-32.png",
  "assets/favicons/favicon-192.png",
  "assets/favicons/favicon-512.png",
];

const contentTypes = {
  ".css": "text/css; charset=utf-8",
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".png": "image/png",
};

function routePath(filePath) {
  return `/${filePath}`;
}

function contentType(filePath) {
  return contentTypes[extname(filePath)] || "application/octet-stream";
}

function ensureParent(filePath) {
  mkdirSync(dirname(filePath), { recursive: true });
}

const assets = {};

for (const filePath of textFiles) {
  assets[routePath(filePath)] = {
    body: readFileSync(filePath, "utf8"),
    contentType: contentType(filePath),
    encoding: "utf8",
  };
}

for (const filePath of binaryFiles) {
  assets[routePath(filePath)] = {
    body: readFileSync(filePath).toString("base64"),
    contentType: contentType(filePath),
    encoding: "base64",
  };
}

assets["/"] = assets["/index.html"];

const serverSource = `const ASSETS = ${JSON.stringify(assets)};

function decodeBase64(base64) {
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);

  for (let index = 0; index < binary.length; index += 1) {
    bytes[index] = binary.charCodeAt(index);
  }

  return bytes;
}

function responseForAsset(asset) {
  const body = asset.encoding === "base64" ? decodeBase64(asset.body) : asset.body;
  return new Response(body, {
    headers: {
      "content-type": asset.contentType,
      "cache-control": asset.contentType.startsWith("image/")
        ? "public, max-age=31536000, immutable"
        : "no-cache",
    },
  });
}

export default {
  async fetch(request) {
    const url = new URL(request.url);
    const asset = ASSETS[url.pathname] || ASSETS["/index.html"];
    return responseForAsset(asset);
  },
};
`;

ensureParent("dist/server/index.js");
writeFileSync("dist/server/index.js", serverSource);

ensureParent("dist/.openai/hosting.json");
writeFileSync("dist/.openai/hosting.json", readFileSync(".openai/hosting.json", "utf8"));

ensureParent("dist/_appgen_meta/appgarden.json");
writeFileSync(
  "dist/_appgen_meta/appgarden.json",
  `${JSON.stringify(
    {
      compatibility_date: "2026-08-03",
      compatibility_flags: [],
    },
    null,
    2,
  )}\n`,
);
