#!/usr/bin/env python3
"""One-shot guard for the lou22 blog series (2026-12-13).

The auto-scope post (WP 1088, Fri 12-18 07:38), the lou-22 post (WP 1077, Sat 12-19) and the index
(WP 1078, Sun 12-20) are written
as if lou-22 is released (operator: "the goal is to have lou-22 released at 19th or before").
Cron runs this at 07:00 on 12-18, 12-19 and 12-20. If release v1.19.0-lou-22 is not a published,
non-pre-release GitHub release, every one of those posts that is still scheduled for the
next 24 hours is set back to draft, and a line goes to the PM alert file. Remove the cron line
after 12-20 (operator 2026-12-13: lou-22 out at the latest 12-17).
"""
import datetime, json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autopublish as a

TAG = "v1.19.0-lou-22"
REPO = "sweden-mesh/MeshCore-lou"
POSTS = (1088, 1077, 1078)
ALERT = os.environ.get("ALERT_FILE", "/srv/share/pm/blog-autopublish-alert.log")


def released():
    r = subprocess.run(["gh", "release", "view", TAG, "-R", REPO, "--json", "isDraft,isPrerelease"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return False
    j = json.loads(r.stdout)
    return not j["isDraft"] and not j["isPrerelease"]


def main():
    if released():
        a.log(f"guard_lou22: {TAG} is released, posts {POSTS} stay scheduled")
        return 0
    wp = a.wp_client()
    soon = datetime.datetime.now() + datetime.timedelta(hours=24)
    for pid in POSTS:
        p = wp.get(f"posts/{pid}")
        due = datetime.datetime.fromisoformat(p["date"])
        if p["status"] == "future" and due <= soon:
            wp.post(f"posts/{pid}", {"status": "draft"})
            msg = f"guard_lou22: {TAG} NOT released, post {pid} ({p['slug']}, due {p['date']}) set back to draft; needs a person"
            a.log(msg)
            with open(ALERT, "a") as out:
                out.write(f"blog autopublish: {msg}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
