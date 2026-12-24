#!/usr/bin/env python3
"""Add "next part" links to the Atari test-rig series once each next part is live.

Operator 2026-12-15 via PM ("1 yes / 2 a"): when each rig part goes live (2027-07-20,
08-02, 08-15; moved 2026-12-24 with the 13-day schedule), link it from the part before it (live edit + rebuild).
Cron runs this at :20 every hour 09-12 on those days. For each pair whose next
part answers 200, the plain "next post" sentence in the earlier part becomes a link, then
the site is rebuilt and checked. Alerts PM if a link isn't live by the 12:20 run.
Remove the cron lines after 2027-08-15.
"""
import datetime, fcntl, os, subprocess, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autopublish as a

BASE = "https://louie.se/projects/"
PAIRS = [  # (earlier WP id, earlier slug, next slug, plain text, linked text)
    (1182, "testing-on-a-real-atari-starting-with-a-fake-one", "first-contact-the-atari-that-heard-itself",
     "That's the next post.", "That's <a href=\"/projects/{n}/\">the next post</a>."),
    (1186, "first-contact-the-atari-that-heard-itself", "giving-the-atari-test-rig-eyes",
     "That's the next post.", "That's <a href=\"/projects/{n}/\">the next post</a>."),
    (1189, "giving-the-atari-test-rig-eyes", "a-stopwatch-in-the-cartridge-port-and-a-sound-chip-nobody-can-hear",
     "Next up, the cartridge port gets turned into a stopwatch,",
     "Next up, <a href=\"/projects/{n}/\">the cartridge port gets turned into a stopwatch</a>,"),
]
LAST_HOUR = 12
ALERT = os.environ.get("ALERT_FILE", "/srv/share/pm/blog-autopublish-alert.log")


def page(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "louie-autopublish"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read().decode("utf-8", "replace")
    except Exception:
        return ""


def fail(msg):
    a.log(f"rig_nextlinks: {msg}; needs a person")
    with open(ALERT, "a") as out:
        out.write(f"blog autopublish: rig_nextlinks: {msg}\n")


def run():
    last = datetime.datetime.now().hour >= LAST_HOUR
    wp = a.wp_client()
    todo = []
    for pid, prev, nxt, plain, linked in PAIRS:
        if f"/projects/{nxt}/" in page(BASE + prev + "/"):
            continue  # already linked and live
        if a.http_status(BASE + nxt + "/") != 200:
            continue  # next part not out yet
        p = wp.get(f"posts/{pid}?context=edit")
        raw = p["content"]["raw"]
        if f"/projects/{nxt}/" not in raw:
            if plain not in raw:
                fail(f"WP {pid}: sentence '{plain}' not found, link not added")
                continue
            wp.post(f"posts/{pid}", {"content": raw.replace(plain, linked.format(n=nxt), 1)})
            a.log(f"rig_nextlinks: WP {pid} now links {nxt} (operator 2026-12-15 via PM)")
        todo.append((prev, nxt))
    if not todo:
        return 0
    env = dict(os.environ, WPTS_UPLOAD=a.UPLOAD_TARGET)
    with open(a.BUILD_LOG, "w") as f:
        rc = subprocess.run(["nice", "-n", "15", os.path.join(a.STATIC, "mkstatic.sh")],
                            cwd=a.STATIC, env=env, stdout=f, stderr=subprocess.STDOUT).returncode
    a.log(f"rig_nextlinks: mkstatic exit {rc}")
    for prev, nxt in todo:
        if f"/projects/{nxt}/" in page(BASE + prev + "/"):
            a.log(f"rig_nextlinks: LIVE {BASE}{prev}/ links {nxt}")
        elif last:
            fail(f"{BASE}{prev}/ has no link to {nxt} after the build (exit {rc})")
    return 0


def main():
    with open(a.LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            return run()
        except SystemExit as e:
            fail(f"ERROR talking to WordPress: {e}")
            return 2
        except Exception as e:
            fail(f"ERROR {type(e).__name__}: {e}")
            return 2


if __name__ == "__main__":
    sys.exit(main())
