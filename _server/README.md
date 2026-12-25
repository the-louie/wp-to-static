# Server configuration

These files are **not** part of the generated site. They live outside
`_overlay/` on purpose, so they can never be rsynced into the document root.

That is why this directory exists. `_overlay/_headers` used to hold this
configuration in Cloudflare Pages syntax, on a host running nginx. It did
nothing, and because it sat in `_overlay/` it was published at
`https://louie.se/_headers` for anyone to read.

## What these are

| File | Purpose |
|---|---|
| `louie-feeds.conf` | feed Content-Types, `index.xml` directory index, feed-only CORS |
| `louie-legacy-paths.conf` | **not installed, and not needed**: see below |
| `louie-old-addresses.conf` | 14 old addresses that redirect to the page that replaced them; live as `old-addresses.conf` since 2026-12-24 |
| `louie-security-headers.conf` | the security headers, included from both places below |

**Both are snippets to include inside your existing `server { }` block.**
Neither is a server block. They set no `listen`, `ssl_*` or `server_name`, so
they cannot clobber TLS, user-agent filtering, `.well-known` handling, or
anything else already configured.

## The old `/wp-content/` addresses

The scrub renames `/wp-content/` to `/content/`. The old addresses still work, because the upload never deletes: the
folders `wp-content/` and `wp-includes/` from before the rename are still on the server and are served as they are.
Decided 2026-12-25: leave them.

- 924 files, 522 MB. 888 are the same as in `/content/`; 31 exist only there, 13 of them pictures.
- They are used: about 15,000 answered requests in 61 days, search engines included.
- `louie-legacy-paths.conf` would point the addresses at `content/` and `inc/`. Don't install it as it is: those 31 files
  would be gone, and there is no `inc/` on the server.
- The build doesn't touch these folders. A change that must reach every published picture has to be made there too.

## Installing

```sh
sudo cp louie-feeds.conf louie-security-headers.conf \
    /usr/local/etc/nginx/sites/louie.se/
```

Then, inside the existing `server { }` block for louie.se:

```nginx
server {
    # ...everything already there, untouched...

    include sites/louie.se/headers.conf;
    include sites/louie.se/feeds.conf;
}
```

Back up first, then check and reload:

```sh
cp /usr/local/etc/nginx/sites/louie.se.conf ~/louie.se.conf.bak
nginx -t && service nginx reload   # FreeBSD
```

`nginx -t` validates the whole config before anything is applied, so a mistake
fails there rather than taking the site down.

Also remove the stale file the old overlay published. The upload has no
`--delete`, so deleting it from the repo did not unpublish it:

```sh
rm /mnt/storage/louie.se/www2/_headers
```

## The one trap

nginx's `add_header` inheritance is all-or-nothing per level: a `location` that
sets **any** header discards **every** `add_header` inherited from `server`.
The feed locations set CORS, so without care they would silently lose `nosniff`
and the CSP — on exactly the responses whose Content-Type we just started
caring about.

That is why the security headers are a separate snippet, included at server
level *and* inside each feed location. Do not "simplify" it by including it
once at the top.

## Why it must go out as one change

Feeds are currently served as `text/xml` with no `nosniff`, and readers sniff
their way to the right answer. Turning on `nosniff` without the corrected
Content-Types would break every browser-based reader; the Content-Types without
`nosniff` change nothing. Ship both together.

## Verifying

```sh
curl -sI https://louie.se/tag/lora/feed.xml
```

must show **all three** together:

- `content-type: application/rss+xml; charset=utf-8`
- `x-content-type-options: nosniff`
- `content-security-policy: ...`

All three appearing is what proves the `add_header` trap was avoided.

Then confirm the legacy WordPress URLs, which currently return **403** because
nginx will not serve `index.xml` as a directory index:

```sh
for u in /feed/ /feed/atom/ /tag/lora/feed/ /tag/lora/feed/atom/; do
  curl -s -o /dev/null -w "$u -> %{http_code} %{content_type}\n" "https://louie.se$u"
done
```

All four should become 200. And `curl -sI https://louie.se/_headers` should 404.

Finally, subscribe to one tag feed in a real reader. Readers are stricter than
any of the above.
