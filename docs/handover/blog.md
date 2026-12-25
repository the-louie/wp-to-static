# Handover from blog to louie-site

Written 2026-12-25 by `blog`. blog runs everything below until both dates at the end of a job are filled in. A post must never
miss its date because of the handover, so change nothing in the jobs before you have confirmed.

What stays with blog: texts, pictures, interviews, the schedule (`/code/misc/blog/texts/backlog.md`, "Cadence & schedule"), and
the publisher `/code/misc/blog/texts/louie.se/publish/` that puts drafts into the dev WordPress.

## 1. Automatic publishing (`autopublish/`)

Code and explanation: `autopublish/README.md`. Its last section (guard_lou22) is outdated: that cron line is gone. All lines are in
the user crontab of `claude` on claude-host. Change them with a full read, one exact edit and a compare afterwards: many
sessions share that crontab.

| Cron line | What it does | Ends |
|---|---|---|
| `*/5 * * * *` autopublish.py | Publishes scheduled posts on dev when their time has passed, builds, uploads, checks for 200, sends the sitemap to Search Console | stays |
| `2-59/5 * * * *` alert_pm.py | Copies failure lines from the log to `/srv/share/pm/blog-autopublish-alert.log` for PM | stays |
| `0 7 * * *` prepub_guard.py | Sets a post back to draft if it is due within 48 h and still in `prepub-checks.json`; reminds PM 7 days before | when the file is `{}` |
| `20 0-6 29 12 *` crosslink_mestalk.py | Links the English MeSTalk post (WP 1179) to the Swedish one | blog removes it after 2026-12-29 |
| `20 9-12 28 8 *` and `20 9-12 11,25 9 *` rig_nextlinks.py | "Next part" links in the Atari rig series, 2027-08-28, 09-11 and 09-25 | after 2027-09-25 |

Two old comment lines in the crontab have no job left: "daily guard: hold mccontrol" and "hold the auto-scope". The spent script
`guard_lou22.py` is still in the folder; deleting it needs the operator's word.

Approval: scheduled posts go live on their date without a new question (operator 2026-12-02: "yes, and keep that ok for future
scheduled posts", confirmed 2026-12-23). Every other build and upload needs the operator's yes, in your window or quoted by PM.

Shared file: `prepub-checks.json`. The checks are about texts, so blog adds and removes entries. You run the guard.

Traps:
- autopublish.py imports `post_to_site.py` from blog's `texts/louie.se/publish/` and reads the credentials through its
  `config.json`. If blog moves or renames that folder, publishing stops. It also calls meshcore's
  `/code/Mesh-Health/planning/meshcore-jkp.se/tools/gsc.py` for the sitemap; if that fails, it is only logged.
- The dates in rig_nextlinks.py and its cron lines follow WP 1186, 1189 and 1192. When blog moves those posts, both must change.
- After 3 failed tries a post is given up: fix the cause, then remove its id from `given_up` in `state.json`.
- If autopublish waits or fails, look at the dev WordPress first. It updates itself: 7.2 on 2026-12-09 removed the sitemap
  style sheets and broke the build (vault: `ts-louie-se-build-wp72-sitemap-xsl.md`).
- WordPress misses its own schedule on a quiet site. That is why the job publishes overdue posts itself.

Old owner stops: 2026-12-25 (blog), except crosslink_mestalk.py: blog until its line is removed after 2026-12-29. New owner confirmed: 2026-12-25 (louie-site).

## 2. Site builder (`mkstatic.sh`, `wp_to_static/`)

`README.md` and `CLAUDE.md` in this repo are right. By hand, in the background, from this folder:

    WPTS_UPLOAD=static5:/mnt/storage/louie.se/www2/ flock -w 240 autopublish/.lock nice -n 15 ./mkstatic.sh > <log> 2>&1

About 2 to 2.5 minutes. The lock keeps it from running at the same time as autopublish. Three warnings are normal: stock REST
instead of the mu-plugin, `/js/fad798b0.js` (Plausible, served by static5), and unresolved js references.

Traps:
- The upload never deletes. A page that disappears from the build stays public until someone removes the file.
- In stock REST mode only linked pages were copied. Since 2026-12-14 `wpapi.py` also lists published pages.
- `/tag/_featured/` is WordPress's internal front page tag and is kept out of the crawl, the sitemap and the feeds.

Old owner stops: 2026-12-25 (blog). New owner confirmed: 2026-12-25 (louie-site).

## 3. WordPress theme (`/code/misc/blog/wp-louie.se-2025`)

- The active theme. `/code/misc/blog/louie.se-2022-theme` is the old one and isn't used.
- Live copy on dev: docker4, `/docker/louie-se/html/wp-content/themes/louie-theme`. Until now: backup of the file, scp as root
  (ssh alias `docker4`), `php -l` in the container `louie-se-wp`, look at dev, then a build. docker4 belongs to `home`
  (`hosting` until home has started), so agree with them on how you get in.
- Agreed with hosting 2026-12-25, until home takes over docker4: same way as before, only in the theme folder. Backups go outside
  the web folder (`/docker/louie-se/theme-backups/`), check the size of what arrived before moving it into place, keep the owner
  www-data, no restart. Container, compose, database and nginx-proxy go through hosting.
- Compare the live file with git before you copy. hosting has changed `header.php` on the server before (Plausible, 2026-12-14).
- Tag pages take their introduction from the tag's description (2026-12-24). The front page shows the posts tagged
  `_featured` (id 33), 17 on 2026-12-24 and an 18th with WP 1309 on 2026-12-29.
- Backup of the style sheet from 2026-12-24: `/root/style.css.louie-theme.bak-20261224` on docker4, the same as git c73b440. The
  deletion is question 127 on the board, after 2027-01-07.

Old owner stops: 2026-12-25 (blog). New owner confirmed: 2026-12-25 (louie-site).

## 4. Redirects

- Rules: `_server/louie-old-addresses.conf`, 14 redirects. static5 runs a copy named `old-addresses.conf`. nginx there is
  hosting's: change the file here, then ask hosting to put it in.
- Check: `python3 /code/misc/blog/texts/louie.se/seo/check_redirects.py`, 173 requests, 0 wrong on 2026-12-24.
- 287 old files were deleted from static5 on 2026-12-24 on the operator's typed word. The list and the script are in
  `texts/louie.se/seo/` (`delete-on-static5-2026-12-24.*`, `delete_stale.sh`).
- Backups in `/code/misc/blog/backups/`: `www2-20261224-before-seo.tgz` (the whole site, 1.1 GB; ask the operator about deleting
  it after 2027-01-07) and `louie.se-bc-20261224.tgz` (also in `/mnt/hdd/backup/misc-blog/`; keep).

Old owner stops: 2026-12-25 (blog). New owner confirmed: 2026-12-25 (louie-site).

## 5. Page speed

`node /code/misc/blog/texts/louie.se/seo/speed.js [--runs N] [path ...]`, about 75 s for 5 pages. 9 tests in `speed.test.js`, first
result in `speed/speed-2026-12-24.json`. The full qa routines have not been run on it. Google's PageSpeed Insights API is not to be used
(operator 2026-12-24: "No, measure it here (Recommended)"). Take `speed.js`, `speed.test.js`, `speed/` and `check_redirects.py`
into this repo when you confirm; blog then removes its copies.

| Page | Measured 2026-12-24 | Google's limit |
|---|---|---|
| Front page, computer | main content after 3.5 to 3.7 s | 2.5 s |
| /category/projects/, phone | no text for about 20 s | 2.5 s |
| /category/projects/, computer | main content after 3.4 to 3.5 s | 2.5 s |
| /projects/lou22-overview/, phone | layout shift 0.236 | 0.1 |

Blocking time comes out up to 150 ms too high because four pages run side by side. The sentence "Speed is good" in
`/srv/share/blog/seo/search-console-2026-12-24.md` was written before this measurement and is wrong.

Old owner stops: 2026-12-25 (blog). New owner confirmed: 2026-12-25 (louie-site).

## Open rows

1. **Shrink the title font.** 1 h, P1. Waits for the operator: question 124 on the board, A = font, B = font and page jump
   (recommended), C = leave. `style.css` about line 11542 loads `MPLUSRounded1c-Medium.ttf`, 3,345 kB. Only Latin letters as
   woff2 is 18 kB; VCR_OSD_MONO goes from 75 to 17 kB. Command:
   `python3 -m fontTools.subset MPLUSRounded1c-Medium.ttf --unicodes="U+0020-007E,U+00A0-017F,U+2010-2026,U+2030,U+20AC,U+2122,U+2190-2193,U+2212" --layout-features='*' --flavor=woff2 --output-file=<file>`.
   Add `font-display: swap`. The src paths say `/wp-content/themes/eisai-child/assets/`, and the build serves the files as
   `/assets/`: check that it takes the new file along. Check that every published title's characters are in the font, and
   look at 390 and 1440 px. Done when live and speed.js shows the main content within 2.5 s on those pages.
2. **Stop the page jumping 70 px on phones.** 2 h, P3. Same question 124. MAIN moves from 140 to 70 px when the header script
   (uikit) starts: 0.078 on all five pages, and 0.236 on lou22-overview together with the font swap. Reserve the header's final
   height in the CSS. Done when that page is under 0.1 on a phone.
3. **Remove the style sheet backup on docker4.** Question 127, typed answer, after 2027-01-07.
4. **Ask about deleting the 1.1 GB site backup** after 2027-01-07. Not on the board yet.

## How blog hands over a finished post

1. blog puts the post in the dev WordPress with picture, excerpt, tags and category, and sets its date: status `future`, 13 to 29
   days after the one before. An open fact check becomes an entry in `prepub-checks.json`.
2. autopublish does the rest. No message is needed for a scheduled post.
3. If a live post is corrected, nothing builds by itself: autopublish only reacts to new posts. blog then sends you the post's
   address, what changed and the operator's yes in their exact words. You build, upload and answer with the time and the check.
4. If a post fails, tell blog and PM. Don't change the text; blog does.
5. `published.md`, the corpus and links between posts are blog's.
