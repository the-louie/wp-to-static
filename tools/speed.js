#!/usr/bin/env node
// Page speed of louie.se, measured with Chrome on this machine (no Google API).
// Usage: node speed.js [--runs N] [path ...]     writes speed/speed-<date>-<time>.json and prints a table
//
// These are lab figures from one machine on a slowed-down line. They show which page is slow and
// why, and can be compared with each other over time. They are not what real visitors get.
// Frames from another site are neither slowed down nor fully counted; louie.se's standard pages have none.
const fs = require('fs');
const path = require('path');

const BASE = 'https://louie.se';
const PAGES = ['/', '/category/projects/', '/projects/stafett/', '/projects/lou22-overview/', '/projects/kobo-weather/'];
// Phone: about what Google's Lighthouse uses (slow 4G, processor four times slower).
const PROFILES = {
  phone: { width: 412, height: 823, dpr: 1.75, mobile: true, cpu: 4, kbps: 1600, rtt: 150 },
  computer: { width: 1350, height: 940, dpr: 1, mobile: false, cpu: 1, kbps: 10000, rtt: 40 },
};
// Checked 2026-12-24 against one page at a time: LCP within 10 %, CLS within 0.01. Blocking time (tbt)
// comes out up to 150 ms too high, so run one page alone before acting on it.
const PARALLEL = 4;
const MAX_WAIT = 30000;
const LIMITS = { lcp: 2500, cls: 0.1, tbt: 200 }; // Google's limits for "good"

function median(xs) {
  if (!xs.length) throw new Error('median of nothing');
  const s = [...xs].sort((a, b) => a - b);
  const m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}

function overLimits(r) {
  // 0 means that no largest paint was reported, so it counts as too slow, not as fast.
  return Object.keys(LIMITS).filter((k) => r[k] > LIMITS[k] || (k === 'lcp' && !r[k]));
}

async function load(browser, url, p) {
  const ctx = await browser.createBrowserContext(); // empty cache, like a first visit
  try {
    const page = await ctx.newPage();
    await page.setViewport({ width: p.width, height: p.height, deviceScaleFactor: p.dpr, isMobile: p.mobile, hasTouch: p.mobile });
    const cdp = await page.createCDPSession();
    await cdp.send('Network.enable');
    await cdp.send('Network.emulateNetworkConditions', {
      offline: false, latency: p.rtt, downloadThroughput: (p.kbps * 1000) / 8, uploadThroughput: (p.kbps * 500) / 8,
    });
    await cdp.send('Emulation.setCPUThrottlingRate', { rate: p.cpu });
    const files = new Map();
    // Requests still under way. Video is left out: a player keeps its download open for as long as it likes.
    const open = new Set();
    cdp.on('Network.requestWillBeSent', (e) => { if (e.type !== 'Media') open.add(e.requestId); });
    cdp.on('Network.loadingFinished', (e) => open.delete(e.requestId));
    cdp.on('Network.loadingFailed', (e) => open.delete(e.requestId));
    // Pictures written into the page itself (data:) are not downloads.
    cdp.on('Network.responseReceived', (e) => { if (!e.response.url.startsWith('data:')) files.set(e.requestId, { url: e.response.url, type: e.type, bytes: 0 }); });
    // Counted as it arrives, because a cancelled download never gets the final figure below.
    cdp.on('Network.dataReceived', (e) => { if (files.has(e.requestId)) files.get(e.requestId).bytes += e.encodedDataLength; });
    cdp.on('Network.loadingFinished', (e) => { if (files.has(e.requestId)) files.get(e.requestId).bytes = e.encodedDataLength; });
    await page.evaluateOnNewDocument(() => {
      window.__v = { lcp: 0, el: '', cls: 0, tbt: 0 };
      new PerformanceObserver((l) => l.getEntries().forEach((e) => {
        window.__v.lcp = e.startTime;
        window.__v.el = `${e.element ? e.element.tagName : '?'} ${e.url.slice(0, 200) || (e.element ? e.element.textContent.trim().slice(0, 60) : '')}`;
      })).observe({ type: 'largest-contentful-paint', buffered: true });
      // Google's figure is the worst group of shifts: less than 1 s between them and at most 5 s in all.
      const group = { sum: 0, first: 0, last: -Infinity };
      new PerformanceObserver((l) => l.getEntries().forEach((e) => {
        if (e.hadRecentInput) return;
        if (e.startTime - group.last >= 1000 || e.startTime - group.first >= 5000) { group.sum = 0; group.first = e.startTime; }
        group.last = e.startTime;
        group.sum += e.value;
        window.__v.cls = Math.max(window.__v.cls, group.sum);
      }))
        .observe({ type: 'layout-shift', buffered: true });
      new PerformanceObserver((l) => l.getEntries().forEach((e) => { window.__v.tbt += Math.max(0, e.duration - 50); }))
        .observe({ type: 'longtask', buffered: true });
    });
    const res = await page.goto(url, { waitUntil: 'load', timeout: 60000 });
    if (!res || res.status() !== 200) throw new Error(`${url}: status ${res && res.status()}`);
    const pause = (ms) => new Promise((r) => setTimeout(r, ms));
    await pause(3000); // late pictures and shifts
    // A picture that is still on its way can become the largest paint, so wait for it, at most MAX_WAIT.
    for (const end = Date.now() + MAX_WAIT; open.size && Date.now() < end;) await pause(250);
    if (open.size) throw new Error(`${url}: a download was not finished ${(MAX_WAIT + 3000) / 1000} s after the page had loaded`);
    await pause(500); // time to paint it
    const v = await page.evaluate(() => {
      const n = performance.getEntriesByType('navigation')[0];
      const f = performance.getEntriesByName('first-contentful-paint')[0];
      return { ...window.__v, ttfb: n.responseStart, fcp: f ? f.startTime : 0, load: n.loadEventEnd };
    });
    const all = [...files.values()];
    return {
      ...v, kb: all.reduce((a, f) => a + f.bytes, 0) / 1024, requests: all.length,
      biggest: all.sort((a, b) => b.bytes - a.bytes).slice(0, 5).map((f) => `${Math.round(f.bytes / 1024)} kB ${f.type} ${f.url}`),
    };
  } finally {
    await ctx.close();
  }
}

function summarize(runs) {
  const out = {};
  for (const k of ['ttfb', 'fcp', 'lcp', 'cls', 'tbt', 'load', 'kb', 'requests']) {
    out[k] = k === 'cls' ? Number(median(runs.map((r) => r[k])).toFixed(3)) : Math.round(median(runs.map((r) => r[k])));
  }
  // A run without a largest paint (0) must not pull the median down, so it counts as the slowest one.
  const lcp = median(runs.map((r) => r.lcp || Infinity));
  out.lcp = Number.isFinite(lcp) ? Math.round(lcp) : 0;
  const last = runs[runs.length - 1];
  return { ...out, lcpRange: [Math.min(...runs.map((r) => r.lcp)), Math.max(...runs.map((r) => r.lcp))].map(Math.round), el: last.el, biggest: last.biggest };
}

function parseArgs(argv) {
  const a = { runs: 2, pages: [] };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--runs') a.runs = Number(argv[++i]);
    else if (argv[i].startsWith('/')) a.pages.push(argv[i]);
    else throw new Error(`unknown argument ${argv[i]}`);
  }
  if (!Number.isInteger(a.runs) || a.runs < 1) throw new Error('--runs needs a whole number, 1 or more');
  if (!a.pages.length) a.pages = PAGES;
  return a;
}

// base and dir are only changed by the tests, which measure a small site of their own.
async function main(argv, { base = BASE, dir = path.join(__dirname, 'speed') } = {}) {
  const args = parseArgs(argv);
  let puppeteer;
  try { puppeteer = require('puppeteer'); } catch {
    puppeteer = require(path.join(require('child_process').execSync('npm root -g').toString().trim(), 'puppeteer'));
  }
  const browser = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', args: ['--disable-dev-shm-usage'] });
  const jobs = args.pages.flatMap((p) => Object.keys(PROFILES).map((name) => ({ page: p, profile: name })));
  const results = new Array(jobs.length);
  let next = 0;
  // Each load has its own slowed-down line and processor, so a few can run side by side.
  const worker = async () => {
    while (next < jobs.length) {
      const i = next++;
      const { page, profile } = jobs[i];
      const runs = [];
      for (let n = 0; n < args.runs; n++) runs.push(await load(browser, base + page, PROFILES[profile]));
      const r = { page, profile, ...summarize(runs) };
      r.over = overLimits(r);
      results[i] = r;
    }
  };
  try {
    await Promise.all(Array.from({ length: PARALLEL }, worker));
    for (const r of results) {
      console.log(`${r.page} ${r.profile}: LCP ${r.lcp || 'not reported, 0'} ms (${r.lcpRange.join('-')}), FCP ${r.fcp}, CLS ${r.cls}, TBT ${r.tbt}, load ${r.load}, ${r.kb} kB, ${r.requests} files, over: ${r.over.join(' ') || 'none'} | ${r.el}`);
    }
  } finally {
    await browser.close();
  }
  fs.mkdirSync(dir, { recursive: true });
  const file = path.join(dir, `speed-${new Date().toLocaleString('sv-SE').replace(' ', '-').replaceAll(':', '')}.json`);
  fs.writeFileSync(file, JSON.stringify({ measured: new Date().toISOString(), runs: args.runs, profiles: PROFILES, limits: LIMITS, results }, null, 1));
  console.log(file);
  return file;
}

module.exports = { median, overLimits, summarize, parseArgs, main, PAGES, LIMITS };
if (require.main === module) main(process.argv.slice(2)).catch((e) => { console.error(e.message); process.exit(1); });
