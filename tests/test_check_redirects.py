"""tools/check_redirects.py against a small local site, so that no request leaves the machine."""
import pathlib
import re
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

ROOT = pathlib.Path(__file__).parents[1]
SCRIPT = ROOT / "tools" / "check_redirects.py"
RULES = ROOT / "_server" / "louie-old-addresses.conf"


def nginx_rules():
    """The rewrite lines that static5 runs, so the script is tested against the real rules."""
    return [(re.compile(a), b.replace("$1", r"\1"))
            for a, b in re.findall(r"^rewrite (\S+) (\S+) permanent;", RULES.read_text(), re.M)]


@pytest.fixture
def site():
    """A site that behaves like louie.se. A test changes `answers` to break one address."""
    rules, answers = nginx_rules(), {}
    config = {"pages": 100, "answers": answers, "empty": []}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            status, where, body = 200, None, ""
            for pattern, target in rules:
                if m := pattern.match(self.path):
                    status, where = 301, m.expand(target)
            if self.path == "/sitemap-posts-post-1.xml":
                body = "".join(f"<loc>https://louie.se/p/{i}/</loc>" for i in range(config["pages"]))
            elif self.path.startswith("/sitemap-") and self.path not in config["empty"]:
                body = "<loc>https://louie.se/</loc>"
            if self.path == "/projects/no-such-page/":
                status = 404
            status, where = answers.get(self.path, (status, where))
            if status == 0:  # hang up without an answer
                self.close_connection = True
                return
            self.send_response(status)
            if where:
                self.send_header("Location", where)
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
    config["url"] = f"http://127.0.0.1:{server.server_port}"
    yield config
    server.shutdown()
    server.server_close()


def check(site):
    return subprocess.run([sys.executable, str(SCRIPT), site["url"]], capture_output=True, text=True, timeout=60)


def test_our_nginx_rules_pass(site):
    r = check(site)
    assert (r.returncode, r.stderr) == (0, "")
    assert r.stdout.startswith("14 old addresses in 3 forms") and r.stdout.endswith(" 0 wrong\n")


@pytest.mark.parametrize("path, answer", [
    ("/projects/", (200, None)),                                  # a redirect is missing
    ("/random/index.html", (302, "/category/random/")),           # not permanent
    ("/uncategorised/timelapse", (301, "/uncategorised/timelapse/")),  # two steps instead of one
    ("/p/7/", (301, "/")),                                        # a page in the sitemap redirects
    ("/projects/", (301, "https://example.com/category/projects/")),  # right path, another host
    ("/projects/", (301, "http://louie.se/category/projects/")),  # falls back to http
    ("/dumpster/", (0, None)),                                    # the server hangs up
    ("/robots.txt", (500, None)),                                 # the server fails
    ("/projects/no-such-page/", (200, None)),                     # a missing page must be a 404
])
def test_one_wrong_answer_is_named_and_fails(site, path, answer):
    site["answers"][path] = answer
    r = check(site)
    assert r.returncode == 1
    assert [line.split()[1] for line in r.stdout.splitlines() if line.startswith("BAD")] == [path]


@pytest.mark.parametrize("pages, ok", [(92, True), (91, False)])  # with 5 fixed addresses and 3 other sitemaps: 100 and 99
def test_too_few_pages_in_the_sitemaps_is_not_a_pass(site, pages, ok):
    site["pages"] = pages
    r = check(site)
    assert (r.returncode == 0) is ok
    assert ("not reliable" in r.stderr) is not ok


def test_a_missing_sitemap_is_not_a_pass(site):
    site["answers"]["/sitemap-posts-page-1.xml"] = (404, None)
    assert check(site).returncode != 0


def test_a_redirect_with_the_sites_own_full_address_passes(site):
    site["answers"]["/projects/"] = (301, site["url"] + "/category/projects/")
    assert check(site).returncode == 0


def test_one_empty_sitemap_is_not_a_pass(site):
    site["empty"] = ["/sitemap-taxonomies-category-1.xml"]
    r = check(site)
    assert r.returncode == 1 and "no pages in sitemap-taxonomies-category-1.xml" in r.stderr
