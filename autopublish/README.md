# autopublish: scheduled posts reach the live louie.se on their own

The operator approved this on 2026-12-02: a post that is scheduled in the dev WordPress
(`status: future`) goes to the live site after its time, with no one asking first. That also
holds for posts scheduled later.

## How it runs

The user crontab on claude-host runs `autopublish.py` every 5 minutes. It uses cron, not a systemd
user timer, because cron kept running on 2026-09-28 when user@1001.service died. Each run does this:

1. It publishes scheduled posts whose time has passed. WordPress only does this itself when someone
   visits the dev site, and on 2026-12-02 the paperboard post was still `future` 40 minutes late.
2. It compares the published posts with `state.json`, the posts already known to be live. If none
   are new, the run ends there quietly, with no build and no upload.
3. If there are new posts, it checks that MemAvailable is at least 1 GB. The build peaks at about
   70 MB, so fleet rule 5's 3 GB limit, which is for jobs over 1 GB, does not apply. It then runs
   `../mkstatic.sh` at nice 15 and requests each new post's live URL.
   - **200:** the post is recorded as live, and the sitemap is sent to Google Search Console (a failure there is
     only logged).
   - **Anything else:** the post is retried on the next runs, 3 times in all, and then given up
     with a `GAVE UP` line in the log.

A lock file stops two runs from overlapping. A post goes live within 5 minutes of its time, plus
about 1 minute for the build.

## Files (none in git except the code)

- `autopublish.log`: one line per event: overdue posts published, new posts, the build's exit code,
  `LIVE` and `NOT LIVE` lines, and errors. The file is cut back to 2000 lines.
- `last-build.log`: the full output of the latest build, overwritten each time.
- `state.json`: the posts that are live, the retry counters, and the posts given up on.

## What stays manual

- Records: `published.md` and `corpus/` in the texts workspace. Look in the log for `LIVE` lines.
- Follow-up edits a post needs once it is live, such as a link from an older post. Those are in the
  texts backlog.
- A post given up on: fix it, then delete its id from `given_up` in `state.json`.

## Commands

```
./autopublish.py           # one run, the same as cron does
./autopublish.py --seed    # mark everything now published as live, deploy nothing
crontab -l | grep autopublish
```

Credentials come through the publisher in `/code/misc/blog/texts/louie.se/publish`, whose
`config.json` names the credentials file. Nothing is copied here.

Deploys never delete files on the server, so a page dropped from the build stays live until
someone removes it.

## guard_lou22.py (one-shot, 2026-12-18..20)

Cron `0 7 18,19,20 12 *`. If `v1.19.0-lou-22` is not a full release on sweden-mesh/MeshCore-lou,
it sets the lou22 auto-scope, release and index posts (WP 1088, 1077, 1078) back to draft when they
are due within 24 h, and writes an ALERT line. Remove the script and its cron line after 2026-12-20.
