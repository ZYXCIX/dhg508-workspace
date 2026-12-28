#!/usr/bin/env node
// Tiny local static server for dist/ (no Pages Functions; rules + BYOK UI only).
import { createServer } from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DIST = path.join(ROOT, 'dist');
const PORT = Number(process.env.PORT || 4173);

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.glb': 'model/gltf-binary',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.svg': 'image/svg+xml',
  '.md': 'text/markdown; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8',
};

const BYOK = {
  configured: false,
  mode: 'byok',
  player_key_required: true,
  provider: 'deepseek',
  active_provider: null,
  model: 'deepseek-chat',
  base_url: 'https://api.deepseek.com',
  deepseek: { has_key: false, model: 'deepseek-chat', base_url: 'https://api.deepseek.com' },
};

const server = createServer(async (req, res) => {
  try {
    const url = new URL(req.url, `http://${req.headers.host || 'localhost'}`);
    let rel = decodeURIComponent(url.pathname);
    if (rel === '/') rel = '/index.html';
    if (rel === '/api/dialogue/status') {
      res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
      res.end(JSON.stringify(BYOK));
      return;
    }
    if (rel.startsWith('/api/')) {
      const isDialogue = rel === '/api/dialogue/say' || rel === '/api/dialogue/auto';
      const hasPlayerKey = isDialogue && String(req.headers['x-deepseek-key'] || '').trim().length > 0;
      let status = 503;
      let payload = {
        ok: false,
        error: 'dialogue_unavailable',
        message: '本地纯静态预览不包含对话 Function；规则、3D 与账本可完整游玩。请使用 wrangler pages dev 或线上站点进行真实对话。',
        llm: BYOK,
      };
      if (isDialogue && !hasPlayerKey) {
        status = 401;
        payload = {
          ok: false,
          error: 'missing_player_api_key',
          message: '请先在“自由对话”页输入你自己的 DeepSeek API Key（不会使用服务器端 Key）。',
          llm: BYOK,
        };
      }
      // Note: the player's key is deliberately neither echoed nor logged here.
      res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
      res.end(JSON.stringify(payload));
      return;
    }
    const file = path.resolve(DIST, `.${rel}`);
    if (!file.startsWith(DIST)) {
      res.writeHead(403); res.end('forbidden'); return;
    }
    let info;
    try { info = await stat(file); } catch { info = null; }
    const target = info && info.isFile() ? file : path.join(DIST, 'index.html');
    const data = await readFile(target);
    const ext = path.extname(target).toLowerCase();
    res.writeHead(200, {
      'Content-Type': MIME[ext] || 'application/octet-stream',
      'Cache-Control': 'no-store',
      'Content-Length': data.length,
    });
    res.end(data);
  } catch (err) {
    res.writeHead(500, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end(String(err));
  }
});
server.listen(PORT, '127.0.0.1', () => {
  console.log(`Static preview: http://127.0.0.1:${PORT}/ (no dialogue Function; BYOK UI + no-key mode)`);
});
