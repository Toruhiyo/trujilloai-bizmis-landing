#!/usr/bin/env node
// Gen 2.0 (2027-01): the four live hero takes (reel/v36h) keep their picture, voice and timing; only the clerk changes.
// This renders the store's own widget with the 2.0 clerk on the same page, frame by frame on a virtual clock, with no
// conversation (so no credits). film/scripts/composite-hero-clerks.py then lays it over the old take.
//   node film/scripts/record-hero-clerks.mjs <hero> --out <dir> [--phases]   frames f###.png, or the highlight's phases p###.png
// <dir>/plan.json: { "frames": n, "u": [per frame: the highlight's progress 0..1, or -1], "open": [per frame: mouth 0..1], "speak": [from, to] }
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';
import { filmTesterToken, installTesterToken } from './el-guard.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const V2 = 'https://cdn.bizmis.ai/common/avatars/v2/models/';
const DEV = {
  phone: { viewport: { width: 360, height: 760 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true },
  tablet: { viewport: { width: 810, height: 1080 }, deviceScaleFactor: 4 / 3, hasTouch: true },
  desktop: { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 4 / 3 },
};
const titles = (list) => `/search?q=${encodeURIComponent(list.map((t) => `(title:"${t}")`).join(' OR '))}&type=product&nobar=1`;
// Oriol 2027-01-02: each speaking store shows a different character, one that fits its voice (Yue stays at Gaming gear)
const ZURI = { avatarModelUrl: `${V2}zuri.glb?v=1`, clothes: 'raglan', accessories: ['hoops-gold'],
  avatarMeshColors: { UPPERBODY_Shirt: '#FFD51C', UPPERBODY_Tee: '#F7F6F4', HEAD_Hat: '#FFD51C', LOWERBODY_Pants: '#1F2A37' } };
const HEROES = {
  fashion: { host: '12-weather-outfitters', dev: 'phone', color: '#F2C94C', path: '/', init: ZURI },
  'fashion-results': { host: '12-weather-outfitters', dev: 'phone', color: '#F2C94C', init: ZURI,
    path: titles(['Navy City Rain Coat', 'Sand City Rain Coat', 'Slate Rain Trench', 'Navy Rain Trench', 'Graphite City Shell Jacket', 'Moss City Shell Jacket']) },
  gaming: { host: 'pulse-forge-2', dev: 'phone', color: '#A855F7', path: '/products/pulseforge-studio-mic-xlr-usb-black',
    init: { avatarModelUrl: `${V2}yue.glb?v=1`, accessories: [] } },
  books: { host: 'paper-and-pine-books', dev: 'tablet', color: '#2A5C42', path: '/products/the-midnight-library',
    init: { avatarModelUrl: `${V2}will.glb?v=1`, accessories: ['stud-one'] } },
  electronics: { host: 'meridian-consumer-electronics', dev: 'desktop', color: '#D1001A',
    path: titles(['Realme GT 6 – Razor Green – 512 GB', 'Honor 200 – Midnight Black – 256 GB', 'Samsung Galaxy S26 Ultra — 512GB — Silver Shadow', 'Xiaomi 14T — Titan Black — 256GB']),
    init: { avatarModelUrl: `${V2}yusuke.glb?v=1`, clothes: 'hoodie', accessories: ['hoop-and-stud'],
      avatarMeshColors: { UPPERBODY_Shirt: '#D1001A', UPPERBODY_Cords: '#F7F6F4', LOWERBODY_Pants: '#1F2A37' } } },
};

const name = process.argv[2];
const hero = HEROES[name];
const arg = (k) => { const i = process.argv.indexOf(k); return i < 0 ? null : process.argv[i + 1]; };
const out = path.resolve(arg('--out'));
const phases = process.argv.includes('--phases');
const plan = phases ? null : JSON.parse(fs.readFileSync(path.join(out, 'plan.json'), 'utf8'));
const fix = JSON.parse(fs.readFileSync(path.join(HERE, 'store-reel-fixes.json'), 'utf8'))[`${hero.host}.myshopify.com`]?.css || '';
const origin = `https://${hero.host}.myshopify.com`;
const spec = DEV[hero.dev];

const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=metal', '--hide-scrollbars', '--force-color-profile=srgb'] });
const ctx = await browser.newContext(spec);
await ctx.addInitScript(installTesterToken, filmTesterToken());
await ctx.addInitScript({ path: path.join(HERE, '../demo-stores/_tools/clock.js') });
await ctx.addInitScript(({ extra, css }) => {
  try { localStorage.setItem('bizmis-subtitles', 'true'); localStorage.setItem('bizmis-debug', '1'); } catch { /* about:blank */ }
  window.__morphMeshes = [];
  Object.defineProperty(Object.prototype, 'morphTargetDictionary', { configurable: true, get() { return undefined; },
    set(v) { Object.defineProperty(this, 'morphTargetDictionary', { value: v, writable: true, configurable: true, enumerable: true }); window.__morphMeshes.push(this); } });
  let api;
  Object.defineProperty(window, 'AvatarVoicechat', { configurable: true, get: () => api, set: (value) => {
    api = value;
    if (typeof value?.init !== 'function') return;
    const init = value.init.bind(value);
    value.init = (config) => { window.__init = { ...config, ...extra }; return init(window.__init); };
  } });
  const add = () => { const s = document.createElement('style'); s.textContent = `${css}\nhtml, html * { cursor: none !important; caret-color: transparent !important; }`; document.head.append(s); };
  if (document.head) add(); else document.addEventListener('DOMContentLoaded', add);
}, { extra: { ...(hero.dev === 'desktop' ? {} : { isMobile: true }), debug: true, restingMouth: 'teeth', avatarQuality: 'high', ...hero.init }, css: fix });
const page = await ctx.newPage();
page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) console.log(m.type(), m.text().slice(0, 300)); });
page.on('pageerror', (e) => console.log('page error:', e.message.slice(0, 200)));
await page.goto(`${origin}/password`, { waitUntil: 'domcontentloaded' });
await page.evaluate(() => document.querySelector('input[type=password]')?.closest('details')?.setAttribute('open', ''));
await page.locator('input[type=password]').first().fill('bizmis', { force: true });
await Promise.all([page.waitForURL((u) => !u.pathname.startsWith('/password')), page.locator('input[type=password]').first().press('Enter')]);
await page.goto(origin + hero.path, { waitUntil: 'load' });
await page.waitForFunction(() => document.querySelector('#bizmis-avatar-embed canvas, .bizmis-viewport-portal-root canvas'), null, { timeout: 20000 }).catch(async (e) => { await page.screenshot({ path: path.join(out, 'fail.png') }); console.log(await page.evaluate(() => `${location.href} init ${!!window.__init} canvases ${document.querySelectorAll('canvas').length} embed ${document.querySelector('#bizmis-avatar-embed')?.innerHTML.slice(0, 300)} portals ${[...document.querySelectorAll('[class*=portal-root]')].map((n) => n.className + n.innerHTML.length)}`)); throw e; });
await page.evaluate(() => {
  const b = document.querySelector('#shopify-pc__banner__btn-accept') || [...document.querySelectorAll('button')].find((n) => !n.closest('[class*="bizmis"], #bizmis-avatar-embed') && /^(accept|accept all|allow all)$/i.test(n.innerText.trim()));
  b?.click();
});
await page.waitForTimeout(7000);   // the widget's still picture has given way to the live clerk

await page.evaluate(({ color }) => {
  const rgb = (() => { const n = parseInt(color.slice(1), 16); return `${n >> 16},${(n >> 8) & 255},${n & 255}`; })();
  const roots = ['#bizmis-avatar-embed', '.bizmis-viewport-portal-root'];
  const find = (s) => [...document.querySelectorAll(roots.map((r) => `${r} ${s}`).join(', '))];
  const card = find('[class*="group/card"]').find((n) => n.getBoundingClientRect().width > 0);
  const glass = find('.backdrop-blur-xl').find((g) => g.classList.contains('absolute') && g.getBoundingClientRect().height > 30 && g.getBoundingClientRect().height < 220);
  const node = card || glass.parentElement; const bar = !card;
  const ring = document.createElement('div'); const gloss = document.createElement('div'); const band = document.createElement('i');
  [ring, gloss].forEach((el) => Object.assign(el.style, { position: 'fixed', pointerEvents: 'none', zIndex: '2147483000', opacity: 0 }));
  gloss.style.overflow = 'hidden';
  Object.assign(band.style, { position: 'absolute', top: '-50%', bottom: '-50%', width: '45%',
    background: 'linear-gradient(100deg, transparent 0%, rgba(255,255,255,0) 20%, rgba(255,255,255,.85) 50%, rgba(255,255,255,0) 80%, transparent 100%)' });
  gloss.append(band); document.body.append(ring, gloss);
  const scale = node.style.scale;
  const k = bar ? Math.min(0.06, Math.max(0.02, (window.innerWidth - 4) / Math.max(1, node.offsetWidth) - 1)) : 0.1;
  // the same highlight as record-store-usecases.mjs installFlair, posed at u (-1: none)
  window.__flairAt = (u) => {
    const on = u >= 0; const lift = on ? Math.sin(Math.PI * u) : 0;
    node.style.transformOrigin = bar ? '50% 100%' : '100% 100%';
    node.style.scale = on ? String((1 + k * lift).toFixed(4)) : scale;
    const r = node.getBoundingClientRect();
    const rad = `${(bar ? r.height / 2 : 12 * (r.width / (node.offsetWidth || r.width))).toFixed(1)}px`;
    [ring, gloss].forEach((el) => Object.assign(el.style, { left: `${r.left}px`, top: `${r.top}px`, width: `${r.width}px`, height: `${r.height}px`, borderRadius: rad, opacity: on ? 1 : 0 }));
    const z = Math.max(r.width, r.height) / 330;
    ring.style.boxShadow = `0 ${10 * z * lift}px ${34 * z * lift}px rgba(${rgb},${0.5 * lift}), 0 0 0 ${4.5 * z * lift}px rgba(${rgb},${0.95 * lift}), 0 0 ${56 * z * lift}px rgba(${rgb},${0.55 * lift})`;
    band.style.left = `${-50 + Math.min(1, Math.max(0, u) / 0.8) * 160}%`;
  };
  // the mouth: the 2.0 face is three meshes with the same shapes (see demo-stores/_shared/talk35.js)
  const SHAPES = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'X']; let open = 0; let shape = 'D';
  const pins = [...new Set(window.__morphMeshes)].filter((m) => m.isMesh && m.morphTargetInfluences && m.morphTargetDictionary?.D != null).map((m) => {
    const at = new Map(SHAPES.filter((s) => m.morphTargetDictionary[s] != null).map((s) => [m.morphTargetDictionary[s], s]));
    const orig = m.morphTargetInfluences;
    m.morphTargetInfluences = new Proxy(orig, { set(t, p, v) { const s = at.get(Number(p)); t[p] = s && open > 0.02 ? (s === shape ? 0.95 * open : 0) : v; return true; } });
    return () => { if (open > 0.02) at.forEach((s, i) => { orig[i] = s === shape ? 0.95 * open : 0; }); };
  });
  window.__mouthAt = (v, s) => { open = v; shape = s; pins.forEach((p) => p()); return pins.length; };
}, { color: hero.color });
await page.evaluate(() => window.__clock.freeze());

fs.mkdirSync(out, { recursive: true });
const shot = (file) => page.screenshot({ path: path.join(out, file) });
const n = phases ? 91 : plan.frames;
const VOWELS = ['D', 'C', 'E', 'D', 'B', 'E', 'C'];
let meshes = 0;
for (let i = 0; i < n; i += 1) {
  const tag = String(i + 1).padStart(3, '0');
  if (phases) { await page.evaluate((u) => window.__flairAt(u), i ? (i - 1) / 89 : -1); await page.evaluate(() => window.__clock.step(0.01)); await shot(`p${tag}.png`); continue; }
  meshes = await page.evaluate(({ i: f, p, v }) => {
    if (p.speak && f === p.speak[0]) { window.dispatchEvent(new CustomEvent('avatar-animation', { detail: { name: 'exaggerated_talking', lifecycle: { times: 3, when: null, duration_in_ms: null }, toolCallId: 'film-talk' } })); window.AvatarVoicechat.setSpeaking?.(true); }
    if (p.speak && f === p.speak[1]) window.AvatarVoicechat.setSpeaking?.(false);
    window.__flairAt(p.u[f] ?? -1);
    return window.__mouthAt(p.open[f] || 0, v);
  }, { i, p: plan, v: VOWELS[Math.floor(i / 5) % VOWELS.length] });
  await page.evaluate(() => window.__clock.step(1000 / 30));
  await shot(`f${tag}.png`);
}
console.log(name, `${n} frames`, `face meshes ${meshes}`, JSON.stringify(await page.evaluate(() => ({ model: window.__init?.avatarModelUrl, clothes: window.__init?.clothes, acc: window.__init?.accessories, stamp: window.__init?.shirtStampUrl, y: window.scrollY, url: location.href.slice(0, 80) }))));
await Promise.race([browser.close(), new Promise((r) => setTimeout(r, 5000))]);
process.exit(0);
