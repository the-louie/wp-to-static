"""Check the old addresses on louie.se: 14 redirects in one step to a page that answers 200, everything else untouched.
Usage: check_redirects.py [base address]"""
import re, sys, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
B = (sys.argv[1] if len(sys.argv) > 1 else 'https://louie.se').rstrip('/')
class No(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a): return None
O = urllib.request.build_opener(No)
def get(p):
    try: r = O.open(urllib.request.Request(B + p, headers={'User-Agent': 'curl/8'}), timeout=20)
    except urllib.error.HTTPError as e: r = e
    except OSError as e: return 0, repr(e)   # no answer: reported as BAD like any other wrong answer
    # Only our own address is taken off, so a redirect to another host or to http is wrong.
    return r.status, (r.headers.get('Location') or '').removeprefix(B)
M = {f'/{c}/': f'/category/{c}/' for c in ('projects', 'random', 'experiments')}
for s, c in {'an-irc-bot-called-landlady': 'projects', 'stealthy-meshcore-builds-plastic-and-paint': 'projects', 'dropped-ceiling-attachments': 'experiments',
             'graph-nordpool-prices-in-home-assistant': 'random', 'problems-with-forced-mesh-node-status-in-esp-idf': 'random', 'quick-and-dirty-phone-stand': 'random', 'timelapse': 'random'}.items(): M[f'/uncategorised/{s}/'] = f'/{c}/{s}/'
M.update({'/projects/second-real-keyboard-prototype/': '/projects/ursa-inspired-keyboard-mk2/', '/projects/ursa-inspired-keyboard-mk1/': '/projects/ursa-inspired-keyboard/',
          '/random/alertsquarer-v1-1/': '/projects/alertsquarer-v1-1/', '/random/arduino-the-port-does-not-exist/': '/random/arduino-windows-the-port-doesnt-exist/'})
# Every address in the sitemaps must still answer 200, not redirect.
pages = ['/', '/feed.xml', '/robots.txt', '/dumpster/', '/OERF-6/']
for m in ('posts-post-1', 'posts-page-1', 'taxonomies-category-1', 'taxonomies-post_tag-1'):
    x = O.open(urllib.request.Request(f'{B}/sitemap-{m}.xml', headers={'User-Agent': 'curl/8'}), timeout=20).read().decode()
    found = re.findall(r'<loc>https?://[^/]+([^<]*)</loc>', x)
    if not found: sys.exit(f'no pages in sitemap-{m}.xml, the check is not reliable')
    pages += found
if len(pages) < 100: sys.exit(f'only {len(pages)} pages found in the sitemaps, the check is not reliable')
want = [(v, (301, b)) for a, b in M.items() for v in (a, a[:-1], a + 'index.html')]
want += [(u, (200, '')) for u in dict.fromkeys(pages + list(M.values()))] + [('/projects/no-such-page/', (404, ''))]
with ThreadPoolExecutor(8) as e: got = list(e.map(lambda w: get(w[0]), want))   # 8 at a time is a light load
bad = 0
for (u, w), g in zip(want, got):
    if g != w: bad += 1; print('BAD', u, g, 'wanted', w)
print(f'{len(M)} old addresses in 3 forms, {len(want)} requests, {bad} wrong'); sys.exit(bool(bad))
