#!/usr/bin/env python3
"""Pass autopublish failures on to PM (operator 2026-12-11: "add the alert to PM").

Runs from cron every 5 minutes, after autopublish. Reads the lines of autopublish.log that are
new since the last run and appends the ones that mean a post did not go live (NOT LIVE,
GAVE UP, a hold_mccontrol error, a Python traceback) to /srv/share/pm/blog-autopublish-alert.log.
PM keeps a waiter on that file, as with atari-hang.log. It sends nothing else and changes nothing.
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "autopublish.log")
OFFSET = os.path.join(HERE, ".alert-offset")
ALERT = os.environ.get("ALERT_FILE", "/srv/share/pm/blog-autopublish-alert.log")
BAD = re.compile(r"NOT LIVE|GAVE UP|Traceback|Error|ERROR|hold_mccontrol.*(fail|error)", re.I)

def main():
    size = os.path.getsize(LOG)
    try:
        start = int(open(OFFSET).read().strip())
    except (OSError, ValueError):
        start = size                      # first run: start from now, don't replay history
    if start > size:                      # log was cut or rotated
        start = 0
    with open(LOG, "rb") as f:
        f.seek(start)
        new = f.read().decode("utf-8", "replace")
        end = f.tell()
    hits = [l for l in new.splitlines() if BAD.search(l)]
    if hits:
        with open(ALERT, "a") as out:
            for l in hits:
                out.write(f"blog autopublish: {l}\n")
    with open(OFFSET, "w") as f:
        f.write(str(end))
    return 0

if __name__ == "__main__":
    sys.exit(main())
