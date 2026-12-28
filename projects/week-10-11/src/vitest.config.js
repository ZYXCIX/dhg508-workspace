import { defineConfig } from 'vitest/config';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SRC_ROOT = path.dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  root: path.resolve(SRC_ROOT, '..'),
  cacheDir: path.resolve(SRC_ROOT, 'node_modules', '.vite'),
  test: {
    environment: 'node',
    globals: true,
    include: ['tests/unit/**/*.spec.js'],
    reporters: ['default'],
  },
});
