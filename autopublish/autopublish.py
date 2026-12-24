#!/usr/bin/env python3
"""Put scheduled louie.se posts on the live site once their time has come.

Run from cron every 5 minutes (see README.md). Each run:

1. Asks the dev WordPress for scheduled (`future`) posts whose time has passed and
   publishes them. WordPress only publishes a scheduled post when someone visits
   the site, so on a quiet dev site it can sit as `future` for hours (it did on
   2026-12-02).
2. Compares the published posts with the ones already known to be live
   (state.json). If none are new, it stops there: no build, no upload.
3. Otherwise it runs ../mkstatic.sh at nice 15 and checks that every new post's
   live URL answers 200. A post that answers 200 is recorded as live. A post that
   doesn't is tried again on the next run, at most MAX_ATTEMPTS times.
4. Sends the sitemap to Google Search Console when a post went live, because Google
   can leave it unread for weeks. If that fails it is only logged.

The operator approved this on 2026-12-02: scheduled posts go live on their dates
without asking first. Records (published.md, corpus) are still done by hand; the
log says which posts went live.

Credentials are read through the publisher in texts/louie.se/publish (its
config.json names the credentials file); nothing is copied here.
"""
import datetime as dt
import fcntl
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.dirname(HERE)
PUBLISHER = "/code/misc/blog/texts/louie.se/publish"
STATE = os.path.join(HERE, "state.json")
LOG = os.path.join(HERE, "autopublish.log")
BUILD_LOG = os.path.join(HERE, "last-build.log")
LOCK = os.path.join(HERE, ".lock")
LIVE_BASE = "https://louie.se"
UPLOAD_TARGET = "static5:/mnt/storage/louie.se/www2/"
GSC = "/code/Mesh-Health/planning/meshcore-jkp.se/tools/gsc.py"  # reads its own credentials
MAX_ATTEMPTS = 3          # deploy tries per post before it is given up on
MIN_MEM_KB = 1_000_000    # the build peaks at ~70 MB; refuse below 1 GB free anyway
LOG_KEEP_LINES = 2000

sys.path.insert(0, PUBLISHER)
from post_to_site import WP, load_env  # noqa: E402


def log(msg):
    line = f"{dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {msg}\n"
    with open(LOG, "a") as f:
        f.write(line)
    if sys.stdout.isatty():
        sys.stdout.write(line)


def trim_log():
    try:
        lines = open(LOG).readlines()
    except FileNotFoundError:
        return
    if len(lines) > LOG_KEEP_LINES:
        open(LOG, "w").writelines(lines[-LOG_KEEP_LINES:])


def wp_client():
    cfg = json.load(open(os.path.join(PUBLISHER, "config.json")))
    env = load_env(cfg.get("credentials_file", "~/.config/louie-blog/credentials.env"))
    base = env.get("LOUIE_BLOG_BASE_URL") or env.get("WP_URL") or cfg.get("base_url")
    user = env.get("LOUIE_BLOG_USER") or env.get("WP_USER")
    token = env.get("LOUIE_BLOG_TOKEN") or env.get("WP_APP_PASSWORD")
    return WP(base, user, token, cfg.get("verify_tls", True))


def all_posts(wp, status):
    out, page = [], 1
    while True:
        batch = wp.get(f"posts?status={status}&per_page=100&page={page}"
                       "&_fields=id,slug,link,date_gmt,status&context=edit") or []
        out += batch
        if len(batch) < 100:
            return out
        page += 1


def live_url(wp, link):
    return LIVE_BASE + link[len(wp.base):] if link.startswith(wp.base) else link


def http_status(url):
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "louie-autopublish"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return 0


def mem_available_kb():
    for line in open("/proc/meminfo"):
        if line.startswith("MemAvailable:"):
            return int(line.split()[1])
    return 0


def submit_sitemap():
    """Tell Google that the sitemap has changed. Never raises: the posts are already live."""
    try:
        r = subprocess.run([sys.executable, GSC, "submit", "sc-domain:louie.se", f"{LIVE_BASE}/sitemap.xml"],
                           capture_output=True, text=True, timeout=60)
        # gsc.py exits 0 even when Google says no; only {"ok": true} means accepted
        ok = r.returncode == 0 and json.loads(r.stdout).get("ok") is True
    except Exception:
        ok = False
    log("sitemap sent to Search Console" if ok else "sitemap was not accepted by Search Console; send it by hand")
    return ok


def load_state():
    try:
        return json.load(open(STATE))
    except FileNotFoundError:
        return None


def save_state(state):
    tmp = STATE + ".tmp"
    json.dump(state, open(tmp, "w"), indent=1, sort_keys=True)
    os.replace(tmp, STATE)


def run(seed=False):
    wp = wp_client()
    now = dt.datetime.now(dt.timezone.utc)

    # 1. Publish scheduled posts that WordPress has not got round to.
    for p in all_posts(wp, "future"):
        when = dt.datetime.fromisoformat(p["date_gmt"]).replace(tzinfo=dt.timezone.utc)
        if when <= now:
            wp.post(f"posts/{p['id']}", {"status": "publish"})
            log(f"published overdue scheduled post {p['id']} {p['slug']} (was due {p['date_gmt']}Z)")

    published = {str(p["id"]): p for p in all_posts(wp, "publish")}
    state = load_state()

    if seed or state is None:
        # First run: everything already published is assumed to be live already.
        state = {"live": {i: p["slug"] for i, p in published.items()}, "attempts": {}, "given_up": {}}
        save_state(state)
        log(f"seeded state with {len(published)} published posts; nothing deployed")
        return 0

    new = {i: p for i, p in published.items()
           if i not in state["live"] and i not in state["given_up"]}
    if not new:
        return 0  # the common case: nothing new, stay quiet

    names = ", ".join(f"{i} {p['slug']}" for i, p in new.items())
    mem = mem_available_kb()
    if mem < MIN_MEM_KB:
        log(f"new post(s) {names}, but only {mem // 1024} MB free; trying next run")
        return 0

    log(f"new post(s): {names}; building and deploying")
    env = dict(os.environ, WPTS_UPLOAD=UPLOAD_TARGET)
    with open(BUILD_LOG, "w") as f:  # overwritten each build; wget alone writes ~20k lines
        rc = subprocess.run(["nice", "-n", "15", os.path.join(STATIC, "mkstatic.sh")],
                            cwd=STATIC, env=env, stdout=f, stderr=subprocess.STDOUT).returncode
    log(f"mkstatic exit {rc} (output in {os.path.basename(BUILD_LOG)})")

    failed = 0
    for i, p in new.items():
        url = live_url(wp, p["link"])
        code = http_status(url) if rc == 0 else None
        if code == 200:
            state["live"][i] = p["slug"]
            state["attempts"].pop(i, None)
            log(f"LIVE {url} -> 200")
        else:
            failed += 1
            n = state["attempts"].get(i, 0) + 1
            state["attempts"][i] = n
            if n >= MAX_ATTEMPTS:
                state["given_up"][i] = p["slug"]
                log(f"GAVE UP on {url} after {n} tries (last status {code}); needs a person")
            else:
                log(f"NOT LIVE {url} (status {code}), try {n} of {MAX_ATTEMPTS}")
    save_state(state)
    if failed < len(new):
        submit_sitemap()
    return 1 if failed else 0


def main():
    seed = "--seed" in sys.argv
    with open(LOCK, "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0  # a run is still going
        try:
            rc = run(seed)
        except SystemExit as e:  # the publisher's die() exits on HTTP errors
            log(f"ERROR talking to WordPress: {e}")
            rc = 2
        except Exception as e:
            log(f"ERROR {type(e).__name__}: {e}")
            rc = 2
        trim_log()
        return rc


if __name__ == "__main__":
    sys.exit(main())
