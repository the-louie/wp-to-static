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

## The other jobs in this folder

All are lines in the same user crontab.

| Job | When | What it does | Ends |
|---|---|---|---|
| `alert_pm.py` | every 5 minutes | copies failure lines from the log to `/srv/share/pm/blog-autopublish-alert.log` | stays |
| `prepub_guard.py` | 07:00 every day | sets a post back to draft when it is due within 48 h and still listed in `prepub-checks.json`; reminds PM 7 days before. blog keeps the list | when the list is `{}` |
| `crosslink_mestalk.py` | 2026-12-29, 00:20 to 06:20 | links the English MeSTalk post to the Swedish one | blog removes it after that day |
| `rig_nextlinks.py` | 2027-08-28, 09-11 and 09-25, 09:20 to 12:20 | adds "next part" links in the Atari rig series | after 2027-09-25 |

`guard_lou22.py` has no cron line any more. It checked that lou-22 was released before its posts went out in December 2026.
