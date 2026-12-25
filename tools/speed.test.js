// Run: node --test tools/speed.test.js   (the last tests start Chrome against a small local site, about 10 s)
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const http = require('node:http');
const os = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const { median, overLimits, summarize, parseArgs, main, PAGES } = require('./speed.js');

const run = (o) => ({ ttfb: 1, fcp: 2, lcp: 3, cls: 0, tbt: 0, load: 4, kb: 5, requests: 6, el: 'P', biggest: [], ...o });

test('median: odd, even, unsorted', () => {
  assert.equal(median([3, 1, 2]), 2);
  assert.equal(median([10, 2]), 6);
  assert.equal(median([10, 9, 100]), 10); // sorted as text, 100 would be in the middle
});
test('median of nothing is an error, not NaN', () => assert.throws(() => median([]), /nothing/));

test('a page exactly on the limits is good', () => assert.deepEqual(overLimits({ lcp: 2500, cls: 0.1, tbt: 200 }), []));
test('each limit is reported when passed', () => assert.deepEqual(overLimits({ lcp: 2501, cls: 0.101, tbt: 201 }), ['lcp', 'cls', 'tbt']));
test('a missing largest paint counts as too slow, not as 0 ms', () => assert.deepEqual(overLimits({ lcp: 0, cls: 0, tbt: 0 }), ['lcp']));

test('summarize takes medians and keeps the range', () => {
  const r = summarize([run({ lcp: 100, cls: 0.1234 }), run({ lcp: 300, cls: 0.1234 }), run({ lcp: 200, cls: 0.1234 })]);
  assert.equal(r.lcp, 200);
  assert.deepEqual(r.lcpRange, [100, 300]);
  assert.equal(r.cls, 0.123); // layout shift keeps three decimals, times are whole ms
});
test('summarize without runs is an error', () => assert.throws(() => summarize([])));

test('arguments: defaults and own pages', () => {
  assert.deepEqual(parseArgs([]), { runs: 2, pages: PAGES });
  assert.deepEqual(parseArgs(['--runs', '1', '/a/']), { runs: 1, pages: ['/a/'] });
});
test('arguments: bad ones are refused', () => {
  for (const bad of [['--runs', '0'], ['--runs', 'x'], ['--runs'], ['--runs', '1.5'], ['https://example.com']]) assert.throws(() => parseArgs(bad));
});

// A small site: a normal page with one picture, a page with nothing to paint, and 404 for the rest.
async function withSite(fn) {
  const server = http.createServer((req, res) => {
    const html = { '/good/': '<h1>Hello from the test</h1><img src="/p.svg" width="20" height="20">', '/blank/': '' }[req.url];
    if (req.url === '/p.svg') { res.setHeader('Content-Type', 'image/svg+xml'); res.end('<svg xmlns="http://www.w3.org/2000/svg"/>'); return; }
    res.statusCode = html === undefined ? 404 : 200;
    res.setHeader('Content-Type', 'text/html');
    res.end(`<!doctype html><title>t</title><link rel="icon" href="data:,">${html || ''}`);
  });
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'speed-test-'));
  try {
    await fn({ base: `http://127.0.0.1:${server.address().port}`, dir: path.join(dir, 'new') });
  } finally {
    server.closeAllConnections();
    server.close();
    fs.rmSync(dir, { recursive: true });
  }
}

test('main measures phone and computer and saves the result', () => withSite(async (site) => {
  const file = await main(['--runs', '1', '/good/', '/blank/'], site);
  const saved = JSON.parse(fs.readFileSync(file));
  // The order is by page, then profile, although the pages are measured side by side.
  assert.deepEqual(saved.results.map((r) => `${r.page} ${r.profile}`), ['/good/ phone', '/good/ computer', '/blank/ phone', '/blank/ computer']);
  const good = saved.results[0];
  assert.match(good.el, /^H1 Hello from the test/);
  assert.ok(good.lcp >= 150, `the phone line has 150 ms delay, got ${good.lcp}`);
  assert.equal(good.requests, 2, 'the page and its picture');
  assert.ok(!good.over.includes('lcp'));
  assert.ok(saved.results[2].over.includes('lcp'), 'a page that paints nothing is not a fast page');
}));

test('a page that does not answer 200 is an error, and nothing is saved', () => withSite(async (site) => {
  await assert.rejects(main(['--runs', '1', '/gone/'], site), /gone\/: status 404/);
  assert.ok(!fs.existsSync(site.dir));
}));

test('the command ends with exit code 1 and one line on a bad argument', () => {
  const r = spawnSync(process.execPath, [path.join(__dirname, 'speed.js'), '--what'], { encoding: 'utf8' });
  assert.equal(r.status, 1);
  assert.equal(r.stderr, 'unknown argument --what\n');
});
