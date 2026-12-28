#!/usr/bin/env node
// Assemble the static Cloudflare Pages build into src/dist/.
import { cp, mkdir, rm, copyFile, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SRC = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const PROJECT = path.resolve(SRC, '..');
const DIST = path.join(SRC, 'dist');
const WEB = path.join(SRC, 'web');
const CORE = path.join(SRC, 'core');

async function main() {
  await rm(DIST, { recursive: true, force: true });
  await mkdir(DIST, { recursive: true });

  for (const name of ['index.html', 'app.js', 'styles.css', 'static-api.js']) {
    await copyFile(path.join(WEB, name), path.join(DIST, name));
  }
  await cp(path.join(WEB, 'vendor'), path.join(DIST, 'vendor'), { recursive: true });

  const assetDir = path.join(DIST, 'assets', '3d');
  await mkdir(assetDir, { recursive: true });
  // Only the four runtime GLBs are shipped; node-map JSON files were build-time
  // research artifacts and are not fetched by web/app.js.
  for (const name of ['gate_scene.glb', 'wilds_scene.glb', 'luoyi_five_scenes.glb', 'river_scene.glb']) {
    await copyFile(path.join(WEB, name), path.join(assetDir, name));
  }

  // static-api.js imports ../core/journey.js, so the browser core sits at dist/core/.
  await cp(CORE, path.join(DIST, 'core'), { recursive: true });
  await cp(path.join(PROJECT, 'data'), path.join(DIST, 'data'), { recursive: true });

  // Required documents are also reachable from the deployed site.
  await mkdir(path.join(DIST, 'docs'), { recursive: true });
  for (const name of ['plan.md', 'user-feedback.md', 'schematic.png']) {
    const src = path.join(PROJECT, 'docs', name);
    if (existsSync(src)) await copyFile(src, path.join(DIST, 'docs', name));
  }

  await writeFile(path.join(DIST, '_headers'), [
    '/vendor/*',
    '  Cache-Control: public, max-age=31536000, immutable',
    '/assets/3d/*',
    '  Cache-Control: public, max-age=86400',
    '/data/*',
    '  Cache-Control: public, max-age=300',
    '/app.js',
    '  Cache-Control: public, max-age=0, must-revalidate',
    '/static-api.js',
    '  Cache-Control: public, max-age=0, must-revalidate',
    '',
  ].join('\n'), 'utf8');

  await writeFile(path.join(DIST, 'robots.txt'), 'User-agent: *\nAllow: /\n', 'utf8');
  console.log('built src/dist/ (static site, Functions deployed separately by wrangler pages deploy)');
}

main().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
