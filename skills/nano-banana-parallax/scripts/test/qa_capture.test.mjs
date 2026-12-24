// Copyright 2026 Google LLC
// SPDX-License-Identifier: Apache-2.0

import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fsp from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { after, before, describe, test } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';
import {
  buildUrl,
  captureFrame,
  extractPageDiagnostics,
  parseCli,
} from '../qa_capture.mjs';

const SCRIPTS_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const QA_CAPTURE_PATH = path.join(SCRIPTS_DIR, 'qa_capture.mjs');

function makeElement({
  tag,
  text = '',
  classes = [],
  attrs = {},
  children = [],
  rect = { left: 10, top: 10, right: 200, bottom: 50, width: 190, height: 40 },
  extra = {},
}) {
  const el = {
    nodeType: 1,
    tagName: tag.toUpperCase(),
    classList: { contains: (c) => classes.includes(c) },
    hasAttribute: (k) => Object.hasOwn(attrs, k),
    getAttribute: (k) => (Object.hasOwn(attrs, k) ? attrs[k] : null),
    children: [],
    childNodes: [],
    parentElement: null,
    get innerText() {
      return [text, ...this.children.map((c) => c.innerText)].filter(Boolean).join(' ');
    },
    get textContent() {
      return this.innerText;
    },
    closest(sel) {
      let cur = this;
      while (cur) {
        if (sel === 'dialog:not([open])' && cur.tagName === 'DIALOG' && !cur.hasAttribute('open')) {
          return cur;
        }
        cur = cur.parentElement;
      }
      return null;
    },
    getBoundingClientRect: () => rect,
    matches(sel) {
      return sel
        .split(',')
        .map((s) => s.trim())
        .some((part) => {
          if (part.startsWith('.')) return classes.includes(part.slice(1));
          if (part.startsWith('[') && part.endsWith(']')) {
            return Object.hasOwn(attrs, part.slice(1, -1));
          }
          return tag.toLowerCase() === part.toLowerCase();
        });
    },
    querySelectorAll(sel) {
      const out = [];
      const walk = (node) => {
        for (const ch of node.children) {
          if (ch.matches(sel)) out.push(ch);
          walk(ch);
        }
      };
      walk(this);
      return out;
    },
    querySelector(sel) {
      return this.querySelectorAll(sel)[0] ?? null;
    },
    ...extra,
  };
  if (text) el.childNodes.push({ nodeType: 3, textContent: text });
  for (const ch of children) {
    ch.parentElement = el;
    el.children.push(ch);
    el.childNodes.push(ch);
  }
  return el;
}

describe('qa_capture CLI entrypoint and import safety', () => {
  test('importing qa_capture.mjs does not launch Chromium or invoke main()', () => {
    const modUrl = pathToFileURL(QA_CAPTURE_PATH).href;
    const res = spawnSync(
      process.execPath,
      ['--input-type=module', '-e', `await import(${JSON.stringify(modUrl)});`],
      { encoding: 'utf8' }
    );
    assert.equal(res.status, 0, `unexpected stderr: ${res.stderr}`);
    assert.equal(res.stdout, '');
    assert.equal(res.stderr, '');
  });

  test('spawns CLI --help cleanly across path casing variants', () => {
    const targets = [QA_CAPTURE_PATH];
    if (process.platform === 'win32') {
      targets.push(
        QA_CAPTURE_PATH[0].toUpperCase() + QA_CAPTURE_PATH.slice(1),
        QA_CAPTURE_PATH[0].toLowerCase() + QA_CAPTURE_PATH.slice(1)
      );
    }

    for (const target of targets) {
      const res = spawnSync(process.execPath, [target, '--help'], { encoding: 'utf8' });
      assert.equal(res.status, 0, `expected exit 0 for ${target}, stderr=${res.stderr}`);
      assert.match(res.stdout, /Usage: node qa_capture\.mjs \[options\]/);
    }
  });
});

describe('parseCli and buildUrl', () => {
  test('parses defaults and explicit CLI options', () => {
    const defaults = parseCli([]);
    assert.equal(defaults.url, 'http://localhost:8124');
    assert.deepEqual(defaults.chapters, ['0.00', '0.25', '0.50', '0.75', '0.96']);
    assert.deepEqual(defaults.transitions, []);
    assert.equal(defaults.waitTimeoutMs, 25000);

    const custom = parseCli([
      '--url', 'http://127.0.0.1:9000/demo',
      '--out-dir', './out',
      '--chapters', '0.0,0.5,1.0',
      '--transitions', '0.2:0.4,0.6:0.8',
      '--reduced-motion-p', '0.0,0.9',
      '--cover-allow-busy-bg',
      '--skip-contrast',
      '--max-luma-std', '0.15',
      '--timeout', '12000',
    ]);
    assert.equal(custom.url, 'http://127.0.0.1:9000/demo');
    assert.equal(custom.outDir, './out');
    assert.deepEqual(custom.chapters, ['0.0', '0.5', '1.0']);
    assert.deepEqual(custom.transitions, [
      { start: 0.2, end: 0.4 },
      { start: 0.6, end: 0.8 },
    ]);
    assert.deepEqual(custom.reducedMotionP, ['0.0', '0.9']);
    assert.equal(custom.coverAllowBusyBg, true);
    assert.equal(custom.skipContrast, true);
    assert.equal(custom.maxLumaStd, 0.15);
    assert.equal(custom.waitTimeoutMs, 12000);
  });

  test('rejects invalid transition ranges and timeout values', () => {
    assert.throws(() => parseCli(['--transitions', '0.4']), /Invalid transition range/);
    assert.throws(() => parseCli(['--transitions', '0.5:0.5']), /End must be > start/);
    assert.throws(() => parseCli(['--transitions', '0.6:0.4']), /End must be > start/);
    assert.throws(() => parseCli(['--timeout', '0']), /Invalid --timeout/);
  });

  test('buildUrl preserves existing parameters and sets new query params', () => {
    const u = buildUrl('http://localhost:8124/index.html?lang=en', { screenshot: 1, p: '0.25' });
    assert.equal(u, 'http://localhost:8124/index.html?lang=en&screenshot=1&p=0.25');
  });
});

describe('captureFrame error resilience', () => {
  let tmpDir;

  before(async () => {
    tmpDir = await fsp.mkdtemp(path.join(os.tmpdir(), 'qa-capture-test-'));
  });

  after(async () => {
    if (tmpDir) await fsp.rm(tmpDir, { recursive: true, force: true });
  });

  test('catches page.goto errors, records summary.pageErrors, sets allPassed=false, and closes page', async () => {
    let closed = false;
    const context = {
      async newPage() {
        return {
          on() {},
          async goto() {
            throw new Error('page.goto: net::ERR_CONNECTION_REFUSED');
          },
          async close() {
            closed = true;
          },
        };
      },
    };
    const summary = { captures: [], contrastAudits: [], pageErrors: [], allPassed: true };
    const result = await captureFrame(
      context,
      summary,
      { outDir: tmpDir, waitTimeoutMs: 1000, coverAllowBusyBg: false },
      { tag: 'qa_1610_p0_000', viewportLabel: '1440x900', url: 'http://localhost:8124/?p=0', pNum: 0 }
    );

    assert.equal(closed, true);
    assert.equal(result.boxes, null);
    assert.equal(result.outPng, path.join(tmpDir, 'qa_1610_p0_000.png'));
    assert.equal(summary.allPassed, false);
    assert.equal(summary.captures.length, 0);
    assert.equal(summary.pageErrors.length, 1);
    assert.equal(summary.pageErrors[0].tag, 'qa_1610_p0_000');
    assert.match(summary.pageErrors[0].errors[0], /ERR_CONNECTION_REFUSED/);
  });

  test('catches #screenshot-ready timeout (preserving pageerror) and allows subsequent frames to succeed', async () => {
    let call = 0;
    const closedPages = [];
    const context = {
      async newPage() {
        const id = ++call;
        const listeners = {};
        if (id === 1) {
          return {
            on(evt, fn) {
              listeners[evt] = fn;
            },
            async goto() {
              listeners.pageerror?.(new Error('Uncaught ReferenceError: initScene is not defined'));
              return { ok: () => true, status: () => 200 };
            },
            async waitForSelector() {
              throw new Error('page.waitForSelector: Timeout 1000ms exceeded waiting for #screenshot-ready');
            },
            async close() {
              closedPages.push(id);
            },
          };
        }
        return {
          on() {},
          viewportSize: () => ({ width: 1440, height: 900 }),
          async goto() {
            return { ok: () => true, status: () => 200 };
          },
          async waitForSelector() {},
          async evaluate(fn, arg) {
            if (arg && typeof arg === 'object' && 'collectBoxesArg' in arg) {
              return {
                boxes: [{ label: 'h1: Hello', color: 'rgb(255, 255, 255)', fontSize: 32, fontWeight: 700, x0: 0, y0: 0, x1: 100, y1: 40, allowBusyBg: false }],
                brokenImages: [],
              };
            }
            return undefined;
          },
          async screenshot() {},
          async close() {
            closedPages.push(id);
          },
        };
      },
    };

    const summary = { captures: [], contrastAudits: [], pageErrors: [], allPassed: true };
    const opts = { outDir: tmpDir, waitTimeoutMs: 1000, coverAllowBusyBg: false };

    const first = await captureFrame(context, summary, opts, {
      tag: 'qa_1610_p0_000',
      viewportLabel: '1440x900',
      url: 'http://localhost:8124/?p=0',
      pNum: 0,
    });
    assert.equal(first.boxes, null);
    assert.equal(summary.allPassed, false);
    assert.equal(summary.pageErrors.length, 1);
    assert.equal(summary.pageErrors[0].errors.length, 2);
    assert.match(summary.pageErrors[0].errors[0], /initScene is not defined/);
    assert.match(summary.pageErrors[0].errors[1], /#screenshot-ready/);

    const boxesJson = path.join(tmpDir, 'qa_1610_p0_500_boxes.json');
    const second = await captureFrame(context, summary, opts, {
      tag: 'qa_1610_p0_500',
      viewportLabel: '1440x900',
      url: 'http://localhost:8124/?p=0.5',
      pNum: 0.5,
      outBoxesJson: boxesJson,
    });
    assert.equal(second.boxes.length, 1);
    assert.equal(summary.captures.length, 1);
    assert.equal(summary.captures[0].tag, 'qa_1610_p0_500');
    assert.equal(summary.allPassed, false);
    assert.deepEqual(closedPages, [1, 2]);

    const written = JSON.parse(await fsp.readFile(boxesJson, 'utf8'));
    assert.equal(written.boxes.length, 1);
    assert.equal(written.boxes[0].label, 'h1: Hello');
  });
});

describe('extractPageDiagnostics wrapper deduplication', () => {
  test('skips wrapper elements containing any matched child selector while keeping direct text and data-qa-text', async () => {
    const root = makeElement({
      tag: 'body',
      children: [
        makeElement({ tag: 'li', children: [makeElement({ tag: 'h4', text: 'Heading Four' })] }),
        makeElement({ tag: 'li', children: [makeElement({ tag: 'figcaption', text: 'Figure Caption' })] }),
        makeElement({ tag: 'li', children: [makeElement({ tag: 'address', text: '123 Ocean Ave' })] }),
        makeElement({
          tag: 'li',
          children: [makeElement({ tag: 'span', classes: ['cover-title'], text: 'Cover Title' })],
        }),
        makeElement({
          tag: 'a',
          children: [makeElement({ tag: 'span', classes: ['brand-mark'], text: 'Brand Mark' })],
        }),
        makeElement({
          tag: 'li',
          children: [makeElement({ tag: 'span', attrs: { 'data-qa-text': '' }, text: 'Explicit QA' })],
        }),
        makeElement({
          tag: 'li',
          children: [makeElement({ tag: 'ul', children: [makeElement({ tag: 'li', text: 'Nested Item' })] })],
        }),
        makeElement({
          tag: 'li',
          text: 'Prefix',
          children: [makeElement({ tag: 'a', text: 'Direct Link' })],
        }),
        makeElement({
          tag: 'li',
          attrs: { 'data-qa-text': '', 'data-qa-label': 'explicit-wrapper' },
          children: [makeElement({ tag: 'h4', text: 'Wrapped Heading' })],
        }),
        makeElement({
          tag: 'dialog',
          children: [makeElement({ tag: 'p', text: 'Closed Dialog Text' })],
        }),
        makeElement({
          tag: 'img',
          attrs: { src: '/broken.webp' },
          extra: { complete: true, naturalWidth: 0 },
        }),
      ],
    });

    const saved = {
      window: globalThis.window,
      document: globalThis.document,
      Node: globalThis.Node,
      getComputedStyle: globalThis.getComputedStyle,
    };

    globalThis.window = { innerWidth: 1440, innerHeight: 900 };
    globalThis.Node = { TEXT_NODE: 3 };
    globalThis.getComputedStyle = () => ({
      display: 'block',
      visibility: 'visible',
      opacity: '1',
      color: 'rgb(255, 255, 255)',
      fontSize: '16px',
      fontWeight: '400',
    });
    globalThis.document = {
      querySelectorAll: (sel) => root.querySelectorAll(sel),
      createElement: () => ({
        width: 1,
        height: 1,
        getContext: () => ({
          fillStyle: '',
          clearRect() {},
          fillRect() {},
          getImageData: () => ({ data: [255, 255, 255, 255] }),
        }),
      }),
    };

    try {
      const fakePage = { evaluate: (fn, arg) => fn(arg) };
      const { boxes, brokenImages } = await extractPageDiagnostics(fakePage, {
        isCoverBeat: true,
        coverAllowBusyBg: true,
        collectBoxes: true,
      });

      assert.deepEqual(brokenImages, ['/broken.webp']);
      assert.deepEqual(
        boxes.map((b) => b.label),
        [
          'h4: Heading Four',
          'figcaption: Figure Caption',
          'address: 123 Ocean Ave',
          'span: Cover Title',
          'span: Brand Mark',
          'span: Explicit QA',
          'li: Nested Item',
          'li: Prefix Direct Link',
          'a: Direct Link',
          'explicit-wrapper',
          'h4: Wrapped Heading',
        ]
      );
      const coverBox = boxes.find((b) => b.label === 'span: Cover Title');
      assert.equal(coverBox.allowBusyBg, true);
    } finally {
      Object.assign(globalThis, saved);
    }
  });
});
