// Run: node --test tools/pictures.test.js   (starts Chrome against a small local site, about 5 s)
const test = require('node:test');
const assert = require('node:assert');
const http = require('node:http');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const { main, tooLarge } = require('./pictures.js');

const pic = (o) => ({ kb: 200, loaded: 1500, shown: 500, dpr: 1, ...o });

test('too large: heavy and clearly wider than the screen can show', () => {
  assert.ok(tooLarge(pic()));
  assert.ok(tooLarge(pic({ kb: 100, loaded: 750 })), 'exactly on both limits');
});
test('not too large: light, nearly right, a sharp screen, or not shown', () => {
  for (const o of [{ kb: 99 }, { loaded: 749 }, { dpr: 3 }, { shown: 0 }]) assert.ok(!tooLarge(pic(o)), JSON.stringify(o));
});

// Pictures of a given width, filled up to 150 kB. SVG has no fixed weight, so it can stand in for a photo.
const svg = (w) => `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${w / 2}"><!--${'x'.repeat(150 * 1024)}--></svg>`;
const srcset = 'srcset="/w1500.svg 1500w, /w700.svg 700w" src="/w1500.svg" width="1500" height="750" style="width:300px;height:150px"';

async function withSite(html, fn, maps = '<loc>https://louie.se/post/</loc>') {
  const server = http.createServer((req, res) => {
    if (req.url === '/moved.svg') { res.writeHead(302, { Location: '/w1500.svg' }); res.end(); return; }
    const w = req.url.match(/^\/w(\d+)\.svg$/);
    if (w) { res.setHeader('Content-Type', 'image/svg+xml'); res.end(svg(Number(w[1]))); return; }
    const body = req.url.startsWith('/sitemap-') ? maps : { '/': '<p>Hi</p>', '/post/': html }[req.url];
    res.statusCode = body ? 200 : 404;
    res.setHeader('ETag', '"1"');
    if (req.headers['if-none-match']) res.statusCode = 304; // a second visit from a shared cache
    res.setHeader('Content-Type', 'text/html');
    res.end(`<!doctype html><link rel="icon" href="data:,">${body || ''}`);
  });
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  try { await fn(`http://127.0.0.1:${server.address().port}`); } finally { server.closeAllConnections(); server.close(); }
}
const names = (list, screen) => list.filter((p) => p.screen === screen).map((p) => `${path.basename(p.src)} ${p.loaded}`);

test('reads the real file width, and finds the file the browser chose for a wrong sizes', () => withSite(
  `<img ${srcset} sizes="1500px">`, async (base) => {
    const r = await main(['/post/'], { base });
    assert.deepEqual(names(r.large, 'computer'), ['w1500.svg 1500']);
    assert.equal(r.all[0].kb, 150);
  },
));
test('a late picture with sizes="auto" is loaded by scrolling and gets the right file', () => withSite(
  `<div style="height:9000px"></div><img ${srcset} sizes="auto, 1500px" loading="lazy">`, async (base) => {
    const r = await main(['/post/'], { base });
    assert.deepEqual(names(r.all, 'computer'), ['w700.svg 700']);
  },
));
test('without paths every page in the sitemaps is read, once', () => withSite('<p>No pictures</p>', async (base) => {
  assert.deepEqual(await main([], { base }), { pages: 2, failed: [], all: [], large: [] });
}));
test('a missing page is reported, and the others are still measured', () => withSite(`<img ${srcset} sizes="1500px">`, async (base) => {
  const r = await main(['/gone/', 'post/'], { base }); // a path without its first slash works too
  assert.deepEqual(r.failed.sort(), ['/gone/ computer: /gone/: status 404', '/gone/ phone: /gone/: status 404']);
  assert.deepEqual(names(r.large, 'computer'), ['w1500.svg 1500']);
}));
test('a redirected picture keeps its weight', () => withSite('<img src="/moved.svg" style="width:300px">', async (base) => {
  assert.equal((await main(['/post/'], { base })).large[0].kb, 150);
}));
test('a missing sitemap is an error', () => withSite('x', async (base) => {
  await assert.rejects(main([], { base: `${base}/nowhere` }), /sitemap-.*status 404/);
}));
test('the command names what was not measured and ends with exit code 1', () => {
  const r = spawnSync(process.execPath, [path.join(__dirname, 'pictures.js'), 'http://127.0.0.1:1/'], { encoding: 'utf8' });
  assert.equal(r.status, 1);
  assert.equal(r.stderr.match(/^not measured: /gm).length, 2, 'once per screen');
});
