#!/usr/bin/env python3
"""One-shot: link the English MeSTalk post to its Swedish version (2026-12-29).

Operator 2026-12-14 (via PM): "2 yes" = on 12-29, once the Swedish MeSTalk post on
jkpg-mesh.se is live, add a link to it at the end of the English post, scheduled.
The Swedish post (jkpg-mesh.se id 105) is scheduled for 2026-12-29 00:00.

Cron runs this at :20 every hour 00-06 on 12-29. Each run:
1. Stops quietly if the live English post already has the link (done).
2. Waits (logs, no alert) while the Swedish URL is not 200; on the last run (06:xx)
   that becomes a NOT LIVE line, which alert_pm.py copies to PM.
3. Appends one paragraph to WP 1179 (only if not there yet), rebuilds and deploys
   the static site the same way autopublish does, and checks the live page.
Remove the cron line after 12-29.
"""
import datetime, fcntl, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autopublish as a

POST = 1179
EN_URL = "https://louie.se/projects/mestalk-atari-mega-ste-on-the-meshcore-mesh/"
SV_URL = "https://jkpg-mesh.se/blog/atari-mega-ste-pa-meshcore"
PARA = ('<p>I also wrote this one in Swedish, for the mesh crowd here in Jönköping: '
        f'<a href="{SV_URL}" target="_blank" rel="noopener noreferrer">'
        'En Atari Mega STE från 1991 på MeshCore-nätet</a> on jkpg-mesh.se.</p>')
LAST_HOUR = 6
ALERT = os.environ.get("ALERT_FILE", "/srv/share/pm/blog-autopublish-alert.log")


def live_has_link():
    import urllib.request
    try:
        req = urllib.request.Request(EN_URL, headers={"User-Agent": "louie-autopublish"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return SV_URL in r.read().decode("utf-8", "replace")
    except Exception:
        return False


def fail(msg):
    a.log(f"crosslink_mestalk: NOT LIVE {msg}; needs a person")
    with open(ALERT, "a") as out:
        out.write(f"blog autopublish: crosslink_mestalk: {msg}\n")


def run():
    if datetime.date.today() != datetime.date(2026, 12, 29):
        return 0  # one-shot for 12-29 only
    if live_has_link():
        a.log("crosslink_mestalk: link already live, nothing to do")
        return 0
    last = datetime.datetime.now().hour >= LAST_HOUR
    code = a.http_status(SV_URL)
    if code != 200:
        if last:
            fail(f"Swedish post {SV_URL} still {code} at the last try")
        else:
            a.log(f"crosslink_mestalk: Swedish post answers {code}, waiting for the next run")
        return 0
    wp = a.wp_client()
    p = wp.get(f"posts/{POST}?context=edit")
    if p["status"] != "publish":
        fail(f"WP {POST} is '{p['status']}', not publish; left alone")
        return 1
    raw = p["content"]["raw"]
    if SV_URL not in raw:
        wp.post(f"posts/{POST}", {"content": raw.rstrip() + "\n" + PARA})
        a.log(f"crosslink_mestalk: added the Swedish link to WP {POST} (operator 2026-12-14 via PM: '2 yes')")
    if a.mem_available_kb() < a.MIN_MEM_KB:
        a.log("crosslink_mestalk: too little free memory to build, trying next run")
        if last:
            fail("no build: too little free memory at the last try")
        return 0
    env = dict(os.environ, WPTS_UPLOAD=a.UPLOAD_TARGET)
    with open(a.BUILD_LOG, "w") as f:
        rc = subprocess.run(["nice", "-n", "15", os.path.join(a.STATIC, "mkstatic.sh")],
                            cwd=a.STATIC, env=env, stdout=f, stderr=subprocess.STDOUT).returncode
    a.log(f"crosslink_mestalk: mkstatic exit {rc}")
    if rc == 0 and live_has_link():
        a.log(f"crosslink_mestalk: LIVE {EN_URL} now links {SV_URL}")
        return 0
    if last:
        fail(f"{EN_URL} has no Swedish link after the build (mkstatic exit {rc})")
    else:
        a.log("crosslink_mestalk: link not live yet after the build, trying next run")
    return 1


def main():
    # Same lock as autopublish.py, so the two never build at the same time.
    with open(a.LOCK, "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX)
        except OSError:
            return 0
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
