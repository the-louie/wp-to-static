#!/usr/bin/env node
// Finds pictures on louie.se that are loaded much larger than they are shown.
// Usage: node pictures.js [path ...]     without paths: every page in the sitemaps. Prints one line per picture, largest waste first.
//
// Each page is opened on a phone and on a computer screen and scrolled through, so that late pictures load too.
const path = require('path');

const SITEMAPS = ['posts-post-1', 'posts-page-1', 'taxonomies-category-1', 'taxonomies-post_tag-1'];
const SCREENS = {
  phone: { width: 412, height: 823, deviceScaleFactor: 1.75, isMobile: true, hasTouch: true },
  computer: { width: 1350, height: 940, deviceScaleFactor: 1 },
};
const PARALLEL = 4;
const MIN_KB = 100; // smaller files are not worth a change
const MIN_RATIO = 1.5; // loaded width against the width the screen can show

// A picture is a finding when it is both heavy and clearly wider than the screen can show.
function tooLarge(p) {
  return p.kb >= MIN_KB && p.shown > 0 && p.loaded / (p.shown * p.dpr) >= MIN_RATIO;
}

async function pictures(browser, base, page, screen) {
  const visit = await browser.createBrowserContext(); // empty cache, like a first visit
  try {
    const tab = await visit.newPage();
    await tab.setViewport(SCREENS[screen]);
    const kb = new Map();
    tab.on('response', async (r) => {
      if (r.request().resourceType() !== 'image' || !r.ok()) return;
      const asked = (r.request().redirectChain()[0] ?? r.request()).url(); // the address in the page, also after a redirect
      try { kb.set(asked, (await r.buffer()).length / 1024); } catch { /* the tab closed first; counted as 0 kB */ }
    });
    const res = await tab.goto(new URL(page, base).href, { waitUntil: 'load', timeout: 60000 });
    if (!res || !res.ok()) throw new Error(`${page}: status ${res && res.status()}`);
    await tab.evaluate(async () => {
      // Scroll like a reader. Setting loading="eager" instead would switch off sizes="auto", and the browser picks other files.
      for (let y = 0; y < document.documentElement.scrollHeight; y += innerHeight / 2) {
        scrollTo(0, y);
        await new Promise((done) => setTimeout(done, 60));
      }
      const ready = Promise.all([...document.images].filter((i) => i.currentSrc).map((i) => i.decode().catch(() => {})));
      await Promise.race([ready, new Promise((done) => setTimeout(done, 15000))]);
    });
    // naturalWidth of a picture with srcset is not the width of the file, so the file is read again on its own.
    const found = await tab.evaluate(() => Promise.all([...document.images].filter((i) => i.currentSrc).map(async (i) => ({
      src: i.currentSrc,
      loaded: await new Promise((done) => { const f = new Image(); f.onload = () => done(f.naturalWidth); f.onerror = () => done(0); setTimeout(() => done(0), 15000); f.src = i.currentSrc; }),
      shown: Math.round(i.getBoundingClientRect().width),
      srcset: i.hasAttribute('srcset'), sized: i.hasAttribute('width') && i.hasAttribute('height'),
    }))));
    return found.filter((p) => !p.src.startsWith('data:'))
      .map((p) => ({ page, screen, dpr: SCREENS[screen].deviceScaleFactor, kb: Math.round(kb.get(p.src) ?? 0), ...p }));
  } finally {
    await visit.close();
  }
}

async function sitemapPages(base) {
  const lists = await Promise.all(SITEMAPS.map(async (m) => {
    const r = await fetch(`${base}/sitemap-${m}.xml`);
    if (!r.ok) throw new Error(`sitemap-${m}.xml: status ${r.status}`);
    return [...(await r.text()).matchAll(/<loc>https?:\/\/[^/]+([^<]*)<\/loc>/g)].map((x) => x[1]);
  }));
  return [...new Set(['/', ...lists.flat()])];
}

async function main(argv, { base = 'https://louie.se' } = {}) {
  const pages = argv.length ? argv : await sitemapPages(base);
  let puppeteer;
  try { puppeteer = require('puppeteer'); } catch {
    puppeteer = require(path.join(require('child_process').execSync('npm root -g').toString().trim(), 'puppeteer'));
  }
  const browser = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', args: ['--disable-dev-shm-usage'] });
  const jobs = pages.flatMap((p) => Object.keys(SCREENS).map((s) => [p, s]));
  const all = [];
  const failed = [];
  try {
    await Promise.all(Array.from({ length: PARALLEL }, async () => {
      while (jobs.length) {
        const job = jobs.shift();
        try { all.push(...await pictures(browser, base, ...job)); } catch (e) { failed.push(`${job.join(' ')}: ${e.message}`); }
      }
    }));
  } finally {
    await browser.close();
  }
  return { pages: pages.length, failed, all, large: all.filter(tooLarge).sort((a, b) => b.kb - a.kb) };
}

module.exports = { main, tooLarge };
if (require.main === module) {
  main(process.argv.slice(2)).then(({ pages, failed, all, large }) => {
    for (const p of large) console.log(`${p.kb} kB, ${p.loaded} px loaded, ${p.shown} px shown x${p.dpr}, ${p.srcset ? 'srcset' : 'no srcset'} | ${p.screen} ${p.page} | ${p.src}`);
    const unique = new Set(all.map((p) => p.src));
    console.log(`${pages} pages, ${unique.size} picture files, ${new Set(large.map((p) => p.src)).size} too large`);
    for (const f of failed) console.error(`not measured: ${f}`);
    if (failed.length) process.exitCode = 1;
  }).catch((e) => { console.error(e.message); process.exit(1); });
}
