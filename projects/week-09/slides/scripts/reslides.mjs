#!/usr/bin/env node
/**
 * Thin wrapper so `npm run dev` / `npm run build` work on Windows and macOS/Linux.
 * Set RESLIDES_DIR to your local clone of https://github.com/boan-anbo/reslides if it is not
 * at ../../../../reslides-main relative to this folder.
 */
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const slidesDir = resolve(here, '..');
const reslides = process.env.RESLIDES_DIR || resolve(slidesDir, '../../../../reslides-main');
const cli = resolve(reslides, 'packages/slidev/bin/reslides.mjs');
if (!existsSync(cli)) {
  console.error('Reslides CLI not found at', cli);
  console.error('Set RESLIDES_DIR to your local clone of boan-anbo/reslides.');
  process.exit(1);
}
const args = process.argv.slice(2);
// `build` is a subcommand; `dev` is the default command (no subcommand).
const res = spawnSync(process.execPath, [cli, ...args], { cwd: slidesDir, stdio: 'inherit' });
process.exit(res.status ?? 1);
