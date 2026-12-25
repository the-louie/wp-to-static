#!/usr/bin/env node
// Page speed of louie.se, measured with Chrome on this machine (no Google API).
// Usage: node speed.js [--runs N] [path ...]     writes speed/speed-<date>.json and prints a table
//
// These are lab figures from one machine on a slowed-down line. They show which page is slow and
// why, and can be compared with each other over time. They are not what real visitors get.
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
const LIMITS = { lcp: 2500, cls: 0.1, tbt: 200 }; // Google's limits for "good"

function median(xs) {
  if (!xs.length) throw new Error('median of nothing');
  const s = [...xs].sort((a, b) => a - b);
  const m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}

function overLimits(r) {
  // No largest paint reported means it came later than we waited, so it counts as too slow, not as 0 ms.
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
    cdp.on('Network.responseReceived', (e) => files.set(e.requestId, { url: e.response.url, type: e.type, bytes: 0 }));
    cdp.on('Network.loadingFinished', (e) => { if (files.has(e.requestId)) files.get(e.requestId).bytes = e.encodedDataLength; });
    await page.evaluateOnNewDocument(() => {
      window.__v = { lcp: 0, el: '', cls: 0, tbt: 0 };
      new PerformanceObserver((l) => l.getEntries().forEach((e) => {
        window.__v.lcp = e.startTime;
        window.__v.el = `${e.element ? e.element.tagName : '?'} ${e.url || (e.element ? e.element.textContent.trim().slice(0, 60) : '')}`;
      })).observe({ type: 'largest-contentful-paint', buffered: true });
      new PerformanceObserver((l) => l.getEntries().forEach((e) => { if (!e.hadRecentInput) window.__v.cls += e.value; }))
        .observe({ type: 'layout-shift', buffered: true });
      new PerformanceObserver((l) => l.getEntries().forEach((e) => { window.__v.tbt += Math.max(0, e.duration - 50); }))
        .observe({ type: 'longtask', buffered: true });
    });
    const res = await page.goto(url, { waitUntil: 'load', timeout: 60000 });
    if (!res || res.status() !== 200) throw new Error(`${url}: status ${res && res.status()}`);
    await new Promise((r) => setTimeout(r, 3000)); // late pictures and shifts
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
      console.log(`${r.page} ${r.profile}: LCP ${r.lcp || 'later than the wait'} ms (${r.lcpRange.join('-')}), FCP ${r.fcp}, CLS ${r.cls}, TBT ${r.tbt}, load ${r.load}, ${r.kb} kB, ${r.requests} files, over: ${r.over.join(' ') || 'none'} | ${r.el}`);
    }
  } finally {
    await browser.close();
  }
  fs.mkdirSync(dir, { recursive: true });
  const file = path.join(dir, `speed-${new Date().toLocaleDateString('sv-SE')}.json`);
  fs.writeFileSync(file, JSON.stringify({ measured: new Date().toISOString(), runs: args.runs, profiles: PROFILES, limits: LIMITS, results }, null, 1));
  console.log(file);
  return file;
}

module.exports = { median, overLimits, summarize, parseArgs, main, PAGES, LIMITS };
if (require.main === module) main(process.argv.slice(2)).catch((e) => { console.error(e.message); process.exit(1); });
