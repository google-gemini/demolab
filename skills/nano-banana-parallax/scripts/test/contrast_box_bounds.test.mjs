// Copyright 2026 Google LLC
// SPDX-License-Identifier: Apache-2.0
import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test, { after } from 'node:test';
import { promisify } from 'node:util';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';
import { checkPixelContrast } from '../layer_pipeline.mjs';

const run = promisify(execFile);

let cached;
let dir;
after(async () => { if (dir) await rm(dir, { recursive: true, force: true }); });
async function images() {
  if (cached) return cached;
  dir = await mkdtemp(join(tmpdir(), 'contrast-box-'));
  const tiny = join(dir, 'white-1x1.png');
  await sharp({ create: { width: 1, height: 1, channels: 3, background: '#ffffff' } }).png().toFile(tiny);
  const buf = Buffer.alloc(100 * 100 * 3);
  for (let y = 0; y < 100; y++) for (let x = 50; x < 100; x++) {
    const i = (y * 100 + x) * 3;
    buf[i] = buf[i + 1] = buf[i + 2] = 255;
  }
  const split = join(dir, 'split.png');
  await sharp(buf, { raw: { width: 100, height: 100, channels: 3 } }).png().toFile(split);
  cached = { tiny, split };
  return cached;
}

test('rejects images smaller than 2x2', async () => {
  const { tiny } = await images();
  await assert.rejects(checkPixelContrast(tiny, [{ label: 'tiny', color: '#ffffff', x0: 0, y0: 0, x1: 1, y1: 1 }]), /too small/);
});

test('rejects inverted and zero-area boxes', async () => {
  const { split } = await images();
  await assert.rejects(checkPixelContrast(split, [{ label: 'inv', color: '#000000', x0: 80, y0: 10, x1: 20, y1: 90 }]), /no area/);
  await assert.rejects(checkPixelContrast(split, [{ label: 'zero', color: '#000000', x: 0, y: 0, w: 0, h: 0 }]), /no area/);
});

test('rejects boxes completely outside the image', async () => {
  const { split } = await images();
  await assert.rejects(checkPixelContrast(split, [{ label: 'oob', color: '#000000', x0: 200, y0: 10, x1: 250, y1: 90 }]), /outside/);
});

test('valid, normalized and partially overlapping boxes still audit', async () => {
  const { split } = await images();
  const ok = await checkPixelContrast(split, [{ label: 'ok', color: '#000000', x0: 60, y0: 10, x1: 90, y1: 90 }]);
  assert.equal(ok.passed, true);
  const partial = await checkPixelContrast(split, [{ label: 'edge', color: '#000000', x0: 90, y0: 10, x1: 140, y1: 90 }]);
  assert.equal(partial.passed, true);
});

test('CLI exits non-zero for an invalid box', async () => {
  const { split } = await images();
  await assert.rejects(run('node', ['layer_pipeline.mjs', 'check-contrast', '--image', split,
    '--region', 'inv|#000000|80,10,20,90'], { cwd: fileURLToPath(new URL('..', import.meta.url)) }));
});
