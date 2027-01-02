#!/usr/bin/env node

import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');   // film/scripts -> the repo root
const OUT_DIR = process.env.PROMO_CLIPS_OUT || path.join(ROOT, 'public/promo');
const FRAME_DIR = path.join(os.tmpdir(), 'promo-clip-rec');
const BASE_URL = process.env.PROMO_FRAMES_URL || 'http://127.0.0.1:8080/';
const FFMPEG = process.env.FFMPEG || 'ffmpeg';
const FPS = 10;
const FRAME_COUNT = 30;
const PAIN_ACTS = ['search-empty', 'filter-hop', 'variant-doubt', 'cart-abandon', 'back-bounce'];
const PAIN_MOTIONS = {
  desktop: ['scroll-up', 'scroll-down', 'wander-near', 'wander-far', 'product-read', 'product-scroll', 'compare', ...PAIN_ACTS],
  phone: ['scroll-up', 'scroll-down', 'product-read', 'product-scroll', 'compare', ...PAIN_ACTS],
  tablet: ['scroll-up', 'scroll-down', 'product-read', 'product-scroll', 'compare', ...PAIN_ACTS],
};
const MOMENTS = [
  'moment-catalog-a',
  'moment-catalog-b',
  'moment-product-a',
  'moment-product-b',
  'moment-compare-a',
  'moment-compare-b',
  'moment-bundle-a',
  'moment-bundle-b',
  'moment-search-a',
  'moment-search-b',
  'moment-variant-a',
  'moment-variant-b',
  'moment-cart-a',
  'moment-cart-b',
  'moment-upsell-a',
  'moment-upsell-b',
];
const LOOKS = ['home-hero', 'collection-dense', 'lookbook', 'list'];
const LOOK_MOTIONS = ['scroll-up', 'scroll-down'];
const LOOK_MOMENTS = ['moment-catalog-a', 'moment-catalog-b', 'moment-search-a'];

const DEVICES = {
  desktop: { width: 1600, height: 1000 },
  phone: { width: 360, height: 760 },
  tablet: { width: 768, height: 1024 },
};
const STILLS_ONLY = process.env.PROMO_STILLS_ONLY === '1';

function clipsFor(device) {
  const onlyMotion = (process.env.PROMO_CLIP_MOTION || '').trim();
  const onlyLook = (process.env.PROMO_CLIP_LOOK || '').trim();
  const onlyTone = (process.env.PROMO_CLIP_TONE || '').trim();
  const clips = [];
  if (!onlyLook || onlyLook === 'classic') {
    for (const motion of PAIN_MOTIONS[device] || PAIN_MOTIONS.desktop) {
      for (const chat of [false, true]) {
        clips.push({ device, motion, chat, tone: 'pain', look: 'classic', moment: false });
      }
    }
    for (const motion of MOMENTS) {
      clips.push({ device, motion, chat: false, tone: 'pitch', look: 'classic', moment: true });
    }
  }
  // Every store look, in pain with and without the dull chatbot, and in
  // several pitch moments, so the sea has more distinct screens.
  for (const look of LOOKS) {
    if (onlyLook && onlyLook !== look) continue;
    for (const motion of LOOK_MOTIONS) {
      for (const chat of [false, true]) {
        clips.push({ device, motion, chat, tone: 'pain', look, moment: false });
      }
    }
    for (const motion of LOOK_MOMENTS) {
      clips.push({ device, motion, chat: false, tone: 'pitch', look, moment: true });
    }
  }
  const keyed = clips.map((clip) => {
    const base = `${clip.tone}-${device}-${clip.motion}-${clip.chat ? '1' : '0'}`;
    const key = clip.look === 'classic' ? base : `${base}-${clip.look}`;
    return { ...clip, key };
  });
  return keyed.filter((clip) => {
    if (onlyMotion && clip.motion !== onlyMotion) return false;
    if (onlyTone && clip.tone !== onlyTone) return false;
    return true;
  });
}

function encodeClip(frames, dest) {
  return new Promise((resolve, reject) => {
    const child = spawn(FFMPEG, [
      '-y',
      '-framerate', String(FPS),
      '-i', path.join(frames, 'frame-%02d.jpg'),
      '-c:v', 'libx264',
      '-pix_fmt', 'yuv420p',
      '-crf', '28',
      '-an',
      '-movflags', '+faststart',
      dest,
    ], { stdio: ['ignore', 'ignore', 'pipe'] });
    let err = '';
    child.stderr.on('data', (chunk) => { err += chunk.toString(); });
    child.on('exit', (code) => {
      if (code === 0) resolve();
      else reject(new Error(err.split('\n').slice(-8).join('\n')));
    });
  });
}

function seaAsset(key, kind) {
  const tone = key.split('-')[0];
  const folder = kind === 'still' ? 'images' : 'videos';
  const ext = kind === 'still' ? 'jpg' : 'mp4';
  const prefix = kind === 'still' ? 'promo-still' : 'promo-clip';
  const name = `${prefix}-${key}.${ext}`;
  return {
    disk: path.join(OUT_DIR, 'sea-of-cards', tone, folder, name),
    url: `/promo/sea-of-cards/${tone}/${folder}/${name}`,
  };
}

function rememberClip(key) {
  const assetsPath = path.join(OUT_DIR, 'film-assets.json');
  const assets = JSON.parse(fs.readFileSync(assetsPath, 'utf8'));
  assets.clips[key] = seaAsset(key, 'clip').url;
  fs.writeFileSync(assetsPath, `${JSON.stringify(assets)}\n`);
}

async function recordDevice(browser, device) {
  const spec = DEVICES[device];
  const page = await browser.newPage({
    viewport: { width: spec.width, height: spec.height },
    deviceScaleFactor: Number(process.env[`PROMO_STILL_SCALE_${device.toUpperCase()}`] || process.env.PROMO_STILL_SCALE || 1),   // v33: hi-res stills for the 4K sea
  });
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  if (STILLS_ONLY) {
    await page.addInitScript(() => {
      document.documentElement.classList.add('is-promo-still');
    });
  }
  if (device === 'phone') {
    await page.addInitScript(() => {
      Object.defineProperty(window, 'innerWidth', { configurable: true, get: () => 1280 });
    });
  }
  const url = new URL(BASE_URL);
  url.searchParams.set('marketing', 'ad-1');
  url.searchParams.set('part', 'pain');
  url.searchParams.set('clip', '1');
  url.searchParams.set('device', device);
  url.searchParams.set('nocover', '1');
  if (STILLS_ONLY) url.searchParams.set('still', '1');
  await page.goto(url.toString(), { waitUntil: 'domcontentloaded', timeout: 30000 });
  await page.waitForFunction(
    () => document.documentElement.classList.contains('is-promo-ready') && document.querySelector('[data-promo-clip-ready]'),
    null,
    { timeout: 60000 },
  );

  // The page fades in after it loads; let it finish before the first shot.
  await page.waitForTimeout(1500);
  let clerkWarm = false;
  for (const clip of clipsFor(device)) {
    const frames = path.join(FRAME_DIR, clip.key);
    fs.rmSync(frames, { recursive: true, force: true });
    fs.mkdirSync(frames, { recursive: true });
    await page.evaluate((next) => {
      window.__promoOpeningFrames.showClip(next);
    }, clip);
    const needsClerk = clip.moment || (clip.device === 'phone' && clip.chat);
    if (needsClerk) {
      await page.waitForFunction(() => {
        const canvas = document.querySelector('#bizmis-avatar-embed canvas');
        if (canvas && canvas.width > 32) return true;
        const bar = document.querySelector('.bizmis-mobile-lite-chat, .bizmis-bar-row');
        if (!bar) return false;
        const box = bar.getBoundingClientRect();
        return box.width > 40 && box.height > 20;
      }, null, { timeout: 20000 }).catch(() => {});
      // Gen 2.0: the widget shows a still picture first and crossfades to the live model; the first shot waits it out
      await page.waitForTimeout(clerkWarm ? 1300 : 6000);
      clerkWarm = true;
    } else {
      await page.waitForTimeout(40);
    }
    if (STILLS_ONLY) {
      // Fit the pose into the visible part of the store, clear of the widget.
      await page.evaluate(() => window.__promoOpeningFrames.fitClip?.());
      await page.waitForTimeout(60);
      await page.evaluate(() => Promise.all([...document.querySelectorAll('*')].flatMap((node) => {
        const image = getComputedStyle(node).backgroundImage;
        return [...image.matchAll(/url\(["']?([^"')]+)/g)].map((match) => new Promise((resolve) => {
          const pic = new Image();
          pic.onload = () => resolve();
          pic.onerror = () => resolve();
          pic.src = match[1];
        }));
      })));
      const still = seaAsset(clip.key, 'still').disk;
      fs.mkdirSync(path.dirname(still), { recursive: true });
      await page.screenshot({ path: still, type: 'jpeg', quality: Number(process.env.PROMO_STILL_QUALITY || 72), timeout: 30000 });
      process.stdout.write(`wrote promo-still-${clip.key}.jpg\n`);
      continue;
    }
    const frameMs = 1000 / FPS;
    for (let index = 0; index < FRAME_COUNT; index += 1) {
      const started = Date.now();
      const file = path.join(frames, `frame-${String(index).padStart(2, '0')}.jpg`);
      await page.screenshot({ path: file, type: 'jpeg', quality: 72, timeout: 15000 });
      const remain = frameMs - (Date.now() - started);
      if (remain > 0) await page.waitForTimeout(remain);
    }
    const still = seaAsset(clip.key, 'still');
    const clipFile = seaAsset(clip.key, 'clip');
    fs.mkdirSync(path.dirname(still.disk), { recursive: true });
    fs.mkdirSync(path.dirname(clipFile.disk), { recursive: true });
    fs.copyFileSync(path.join(frames, 'frame-00.jpg'), still.disk);
    await encodeClip(frames, clipFile.disk);
    fs.rmSync(frames, { recursive: true, force: true });
    rememberClip(clip.key);
    process.stdout.write(`wrote promo-clip-${clip.key}.mp4\n`);
  }
  await page.close();
}

async function main() {
  fs.mkdirSync(FRAME_DIR, { recursive: true });
  const { chromium } = await import('playwright');
  const browser = await chromium.launch({
    headless: true,
    channel: process.env.PROMO_FRAMES_CHANNEL || 'chrome',
  });
  const only = (process.env.PROMO_CLIP_DEVICE || '').trim();
  const devices = only ? [only] : Object.keys(DEVICES);
  for (const device of devices) await recordDevice(browser, device);
  await browser.close();
  process.stdout.write('clip recording done\n');
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
