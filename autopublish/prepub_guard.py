#!/usr/bin/env python3
"""Pre-publish guard for scheduled louie.se posts that still have an open check (2026-12-15).

The operator scheduled the 6 reserve posts on 2026-12-15 ("1 yes / 2 a" via PM), with the
pre-publish checks kept. prepub-checks.json lists the posts whose check is still open
(blog removes an entry when its check is done). Cron runs this daily at 07:00:
- a post due within 7 days with an open check: one reminder line to PM's alert file;
- a post due within 48 hours with an open check: set back to draft + alert, so it never
  goes out with stale text.
"""
import datetime, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autopublish as a

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = os.path.join(HERE, "prepub-checks.json")
ALERT = os.environ.get("ALERT_FILE", "/srv/share/pm/blog-autopublish-alert.log")


def alert(msg):
    a.log(msg)
    with open(ALERT, "a") as out:
        out.write(f"blog autopublish: {msg}\n")


def main():
    checks = json.load(open(CHECKS))
    if not checks:
        return 0
    wp = a.wp_client()
    now = datetime.datetime.now()
    changed = False
    for pid, c in checks.items():
        p = wp.get(f"posts/{pid}")
        if p["status"] != "future":
            continue
        due = datetime.datetime.fromisoformat(p["date"])
        left = due - now
        if left <= datetime.timedelta(hours=48):
            wp.post(f"posts/{pid}", {"status": "draft"})
            alert(f"prepub_guard: post {pid} ({c['post']}, due {p['date']}): set back to draft, its check is still open: {c['open']}; needs a person")
        elif left <= datetime.timedelta(days=7) and not c.get("reminded"):
            alert(f"prepub_guard: reminder, post {pid} ({c['post']}) is due {p['date']} and its check is still open: {c['open']}")
            c["reminded"] = now.isoformat(timespec="minutes")
            changed = True
    if changed:
        json.dump(checks, open(CHECKS, "w"), indent=2, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
