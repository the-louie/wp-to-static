# CLAUDE.md — wp-to-static

Static-site generator for **louie.se**. Crawls a locally-hosted WordPress with
`wget`, then transforms the mirror in Python and rsyncs it to the public nginx
host. Personal tool, not a general exporter. `README.md` is the authoritative
reference — read it for the stage-by-stage detail; this file is the working
context an agent needs on top of it.

## State of the project

The bash + Node pipeline (`mkstatic.sh`, `textreplace_*.sh`, `bake-js.js`) is
**gone**; the port to Python is done and lives on `main`. `./mkstatic.sh` is now a thin wrapper that builds the venv and calls
`python -m wp_to_static`. So "convert to a well-formed Python project" is
already achieved — further work is refinement, not conversion.

## Build host

The WordPress instance is at **`https://louie-se.i.louie.se/`** (hyphen). Its
TLS certificate validates cleanly, so `verify_tls` stays on and `WPTS_INSECURE`
is not needed. Earlier homes — `localhost:8000` and `louie_se.i.louie.se`
(underscore, cert would not validate) — are in `DEFAULT_LEGACY_HOSTS` because
post guids and content URLs baked at creation time still point at them.

## Running it

```sh
./mkstatic.sh                 # build + upload (first run builds .venv via uv)
./mkstatic.sh --skip upload   # build only, into ./output
./mkstatic.sh --dry-run       # build, preview the rsync file list
.venv/bin/python -m pytest    # the test suite, all offline against fixtures
```

Needs `wget`, `curl`, `rsync`, and `uv` on PATH. `--upload` is opt-in; the bare
command from the wrapper adds it. The `verify` stage refuses to upload a build
that lost pages or leaked a WordPress fingerprint. An upload changes the live
site, so run one by hand only on the operator's go.

## Where things live

- `wp_to_static/` — the package. One stage per concern: `mirror` (crawl/fetch),
  `feeds`, `rewrite`, `scrub`, `overlay`, `bake`, `verify`, `publish`, `wpapi`
  (mu-plugin client). `__main__.py` is the ordered pipeline; `config.py` is the
  single frozen `Config` every stage shares.
- `config.py` — **all site-specific values** (hosts, domain, upload target,
  excluded category, byline target). Change config here, not in stages.
- `wp-plugin/louie-static-build.php` — mu-plugin on the build WP only; makes WP
  emit its own canonical URLs/term membership. Build warns loudly and degrades
  to stock REST without it. Needs `LOUIE_STATIC_BUILD_SECRET` in `wp-config.php`
  and the same secret in repo `.env` as `WPTS_API_SECRET` (gitignored).
- `_overlay/` — files copied verbatim into the site (robots.txt, `.well-known`).
- `_server/` — nginx include snippets, **deployed manually**, never rsynced.
  `louie-legacy-paths.conf` is not installed: the old `/wp-content/` folder is still on
  the server and stays there (`_server/README.md`).
- `autopublish/` — cron jobs that put scheduled posts on the live site when their time comes; see its
  `README.md`. Run by the blog session (`/code/misc/blog/texts`).
- `TODO.md` — carried-over review items. `__doc/code_reviews/` — past reviews.

## Conventions / gotchas

- Config comes from env + repo `.env` (`WPTS_LOCAL_URL`, `WPTS_DOMAIN`,
  `WPTS_OUTPUT`, `WPTS_UPLOAD`, `WPTS_API_SECRET`, `WPTS_INSECURE`). The ssh
  identity for upload lives in the uploading user's `~/.ssh/config`, never here.
- Upload omits `--delete` on purpose (would wipe ACME challenges under
  `.well-known/`). Nothing is deleted remotely, so "it loads in a browser" does
  not prove the generator still produces it — clear stale files by path.
- Feeds are generated, not scraped, and cross-checked against WordPress's own
  feeds each build. `guid` values are copied verbatim — never rewrite them.
- Cron (`autopublish/`) builds from this working tree, not from a commit. Before you leave changes in `wp_to_static/` half finished, check that
  no scheduled post is due (2026-12-25).
- Do not put secrets (the API secret, ssh keys) in the repo or in any note.

## The louie-site session
This folder is home to the session `louie-site`: louie.se's site builder (here), WordPress theme (`../wp-louie.se-2025`),
automatic publishing (`autopublish/`) and its timers, page speed and redirects. The texts are blog's, the servers hosting's and home's.

## How this session works
- Its duties are the row in `/code/__project_manager/louie/SESSIONS.md`. Anything outside goes to the session that has it, or to PM.
- Work runs through `sprint-superloop` over `docs/planning/` (global CLAUDE.md).
- PM starts and suspends this session. Keep everything needed to go on in files (`docs/`, the vault), not only in the
  conversation. Timers live in systemd or cron, never only in the session: they stop when it is suspended.
- Read `docs/handover/` first: what the earlier owners wrote. A job, timer or script is yours only when its old owner and
  you have both confirmed the takeover in that file. Until then the old owner runs it.
- Commits: author `The louie <github@louie.se>`, no Claude lines. The operator pushes.
