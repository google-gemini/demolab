// Copyright 2026 Google LLC
// SPDX-License-Identifier: Apache-2.0

import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fsp from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { after, before, describe, test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';
import sharp from 'sharp';
import {
  checkPixelContrast,
  cleanRgbaLayer,
  inspectAlphaBounds,
  isMainModule,
  parseCssColor,
  parseNum,
} from '../layer_pipeline.mjs';

const SCRIPTS_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const LAYER_PIPELINE_PATH = path.join(SCRIPTS_DIR, 'layer_pipeline.mjs');

describe('isMainModule and CLI entrypoint', () => {
  test('returns false for empty entry path or unrelated script', () => {
    const moduleUrl = pathToFileURL(LAYER_PIPELINE_PATH).href;
    assert.equal(isMainModule(undefined, moduleUrl), false);
    assert.equal(isMainModule('', moduleUrl), false);
    assert.equal(isMainModule(path.join(SCRIPTS_DIR, 'qa_capture.mjs'), moduleUrl), false);
  });

  test('matches exact module path and handles case-insensitive win32 vs case-sensitive posix', () => {
    const moduleUrl = pathToFileURL(LAYER_PIPELINE_PATH).href;
    assert.equal(isMainModule(LAYER_PIPELINE_PATH, moduleUrl), true);

    if (process.platform === 'win32') {
      const lowerDrive = LAYER_PIPELINE_PATH[0].toLowerCase() + LAYER_PIPELINE_PATH.slice(1);
      const upperDrive = LAYER_PIPELINE_PATH[0].toUpperCase() + LAYER_PIPELINE_PATH.slice(1);
      assert.equal(isMainModule(lowerDrive, pathToFileURL(upperDrive).href, 'win32'), true);
      assert.equal(isMainModule(upperDrive, pathToFileURL(lowerDrive).href, 'win32'), true);

      const flippedBase = path.join(SCRIPTS_DIR, 'LAYER_PIPELINE.MJS');
      assert.equal(isMainModule(flippedBase, moduleUrl, 'win32'), true);
    }

    const missingA = path.join(SCRIPTS_DIR, '__NonExistentEntry__.mjs');
    const missingB = path.join(SCRIPTS_DIR, '__nonexistententry__.mjs');
    assert.equal(isMainModule(missingA, pathToFileURL(missingB).href, 'win32'), true);
    assert.equal(isMainModule(missingA, pathToFileURL(missingB).href, 'linux'), false);
  });

  test('spawns CLI --help with canonical and Windows drive-letter casing variants', () => {
    const targets = [LAYER_PIPELINE_PATH];
    if (process.platform === 'win32') {
      targets.push(
        LAYER_PIPELINE_PATH[0].toUpperCase() + LAYER_PIPELINE_PATH.slice(1),
        LAYER_PIPELINE_PATH[0].toLowerCase() + LAYER_PIPELINE_PATH.slice(1)
      );
    }

    for (const target of targets) {
      const res = spawnSync(process.execPath, [target, '--help'], { encoding: 'utf8' });
      assert.equal(res.status, 0, `expected exit 0 for ${target}, stderr=${res.stderr}`);
      assert.match(res.stdout, /Usage: node layer_pipeline\.mjs <subcommand>/);
    }
  });

  test('importing layer_pipeline.mjs does not invoke main()', () => {
    const modUrl = pathToFileURL(LAYER_PIPELINE_PATH).href;
    const res = spawnSync(
      process.execPath,
      ['--input-type=module', '-e', `await import(${JSON.stringify(modUrl)});`],
      { encoding: 'utf8' }
    );
    assert.equal(res.status, 0, `unexpected stderr: ${res.stderr}`);
    assert.equal(res.stdout, '');
    assert.equal(res.stderr, '');
  });
});

describe('parseNum', () => {
  test('parses finite numbers within bounds and rejects invalid values', () => {
    assert.equal(parseNum('42', 'n', 0, 100), 42);
    assert.equal(parseNum(' 0.5 ', 'n', 0, 1, true), 0.5);
    assert.throws(() => parseNum('0', 'n', 0, 1, true), /Invalid n/);
    assert.throws(() => parseNum('-1', 'n', 0, 1), /Invalid n/);
    assert.throws(() => parseNum('101', 'n', 0, 100), /Invalid n/);
    assert.throws(() => parseNum('', 'n'), /Invalid n/);
    assert.throws(() => parseNum('abc', 'n'), /Invalid n/);
  });
});

describe('parseCssColor', () => {
  test('parses hex colors (3, 4, 6, and 8 digits)', () => {
    assert.deepEqual(parseCssColor('#fff'), [255, 255, 255, 1]);
    assert.deepEqual(parseCssColor('#0000'), [0, 0, 0, 0]);
    assert.deepEqual(parseCssColor(' #112233 '), [17, 34, 51, 1]);
    const [r, g, b, a] = parseCssColor('#11223380');
    assert.deepEqual([r, g, b], [17, 34, 51]);
    assert.ok(Math.abs(a - 128 / 255) < 1e-9);
  });

  test('parses legacy comma-separated rgb/rgba including percentage alpha', () => {
    assert.deepEqual(parseCssColor('rgb(10, 20, 30)'), [10, 20, 30, 1]);
    assert.deepEqual(parseCssColor('rgba(255, 255, 255, 0.8)'), [255, 255, 255, 0.8]);
    assert.deepEqual(parseCssColor('rgba(255, 255, 255, .25)'), [255, 255, 255, 0.25]);
    assert.deepEqual(parseCssColor('rgba(255, 255, 255, 80%)'), [255, 255, 255, 0.8]);
    assert.deepEqual(parseCssColor('rgb(255, 255, 255, 0%)'), [255, 255, 255, 0]);
    assert.deepEqual(parseCssColor('rgba(0, 128, 255, 100%)'), [0, 128, 255, 1]);
  });

  test('parses CSS Color 4 space-separated rgb/rgba with numeric or percentage alpha', () => {
    assert.deepEqual(parseCssColor('rgb(255 255 255)'), [255, 255, 255, 1]);
    assert.deepEqual(parseCssColor('rgba(10 20 30)'), [10, 20, 30, 1]);
    assert.deepEqual(parseCssColor('rgb(255 255 255 / 0.8)'), [255, 255, 255, 0.8]);
    assert.deepEqual(parseCssColor('rgb(255 255 255 / .5)'), [255, 255, 255, 0.5]);
    assert.deepEqual(parseCssColor('rgb(255 255 255/0.25)'), [255, 255, 255, 0.25]);
    assert.deepEqual(parseCssColor('rgb(255 255 255 / 80%)'), [255, 255, 255, 0.8]);
    assert.deepEqual(parseCssColor('RGBA( 10   20   30  /  50% )'), [10, 20, 30, 0.5]);
  });

  test('rejects out-of-range channels/alpha and malformed mixed syntax', () => {
    const outOfRange = [
      'rgb(256, 0, 0)',
      'rgb(256 0 0)',
      'rgb(0, 255.1, 0)',
      'rgba(255, 255, 255, 1.01)',
      'rgb(255 255 255 / 1.5)',
      'rgba(255, 255, 255, 101%)',
      'rgb(255 255 255 / 120%)',
    ];
    for (const c of outOfRange) {
      assert.throws(() => parseCssColor(c), /Invalid (RGB channel|alpha)/, `expected range error for ${c}`);
    }

    const malformed = [
      'rgb(-1, 0, 0)',
      'rgb(255 255 255 / -0.5)',
      'rgb(255, 255, 255 / 0.8)',
      'rgb(255 255 255, 0.8)',
      'rgb(255, 255 255)',
      'rgb(255 255, 255)',
      'rgb(255 255 255 0.8)',
      'rgb(255 255 255 /)',
      'rgb(255, 255, 255,)',
      'rgb(255 255 255 / 80%%)',
      'rgb(255., 0, 0)',
      'hsl(0, 100%, 50%)',
      '',
      null,
    ];
    for (const c of malformed) {
      assert.throws(() => parseCssColor(c), /Unsupported color format/, `expected syntax error for ${c}`);
    }
  });
});

describe('image pipeline and contrast audit with sharp', () => {
  let tmpDir;
  let blackSrgbPng;
  let gray1WhitePng;
  let gray2HalfAlphaPng;

  before(async () => {
    // Disable libvips operation cache so Windows does not keep open handles on temp files during cleanup.
    sharp.cache(false);
    tmpDir = await fsp.mkdtemp(path.join(os.tmpdir(), 'nb-parallax-test-'));

    blackSrgbPng = path.join(tmpDir, 'black_srgb.png');
    await sharp({
      create: { width: 40, height: 40, channels: 3, background: { r: 0, g: 0, b: 0 } },
    })
      .png()
      .toFile(blackSrgbPng);

    gray1WhitePng = path.join(tmpDir, 'gray1_white.png');
    await sharp(Buffer.alloc(40 * 40, 255), { raw: { width: 40, height: 40, channels: 1 } })
      .toColorspace('b-w')
      .png()
      .toFile(gray1WhitePng);

    const raw2 = Buffer.alloc(40 * 40 * 2);
    for (let y = 0; y < 40; y++) {
      for (let x = 0; x < 40; x++) {
        const idx = (y * 40 + x) * 2;
        raw2[idx] = 200;
        raw2[idx + 1] = y < 20 ? 0 : 255;
      }
    }
    gray2HalfAlphaPng = path.join(tmpDir, 'gray2_half_alpha.png');
    await sharp(raw2, { raw: { width: 40, height: 40, channels: 2 } })
      .toColorspace('b-w')
      .png()
      .toFile(gray2HalfAlphaPng);
  });

  after(async () => {
    if (tmpDir) await fsp.rm(tmpDir, { recursive: true, force: true });
  });

  test('checkPixelContrast accepts CSS Color 4 syntax and matches legacy rgba()', async () => {
    const baseline = await checkPixelContrast(blackSrgbPng, [
      { label: 'legacy', color: 'rgba(255, 255, 255, 0.8)', x0: 0, y0: 0, x1: 40, y1: 40 },
    ]);
    const css4 = await checkPixelContrast(blackSrgbPng, [
      { label: 'space-dec', color: 'rgb(255 255 255 / 0.8)', x0: 0, y0: 0, x1: 40, y1: 40 },
      { label: 'space-pct', color: 'rgb(255 255 255 / 80%)', x0: 0, y0: 0, x1: 40, y1: 40 },
      { label: 'comma-pct', color: 'rgba(255, 255, 255, 80%)', x0: 0, y0: 0, x1: 40, y1: 40 },
    ]);

    assert.equal(baseline.passed, true);
    assert.equal(css4.passed, true);
    for (const r of css4.results) {
      assert.equal(r.passed, true);
      assert.ok(Math.abs(r.medRatio - baseline.results[0].medRatio) < 1e-9);
    }
  });

  test('grayscale 1-channel and 2-channel PNGs work accurately across pipeline helpers', async () => {
    const contrast1 = await checkPixelContrast(gray1WhitePng, [
      { label: 'white-on-white', color: '#ffffff', x0: 0, y0: 0, x1: 40, y1: 40 },
    ]);
    assert.equal(contrast1.passed, false);
    assert.equal(contrast1.results[0].medRatio, 1);

    const outWebp = path.join(tmpDir, 'gray2_clean.webp');
    await cleanRgbaLayer(gray2HalfAlphaPng, outWebp, {
      canvasSize: [40, 40],
      minNeighbors: 1,
      windowRadius: 1,
    });
    const outMeta = await sharp(outWebp).metadata();
    assert.equal(outMeta.width, 40);
    assert.equal(outMeta.height, 40);
    assert.equal(outMeta.hasAlpha, true);

    const logs = [];
    const origLog = console.log;
    console.log = (...args) => logs.push(args.join(' '));
    try {
      await inspectAlphaBounds(gray2HalfAlphaPng);
    } finally {
      console.log = origLog;
    }
    assert.match(logs.join('\n'), /transparent=50\.0%/);
    assert.match(logs.join('\n'), /anchored outer borders: left, right, bottom/);
  });
});
