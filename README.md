# joyeer.net

The official website for the [Joyeer programming language](https://github.com/joyeer-lang/joyeer) — hosting the **homepage**, **language specification (`/specs/`)**, **blog (`/blog/`)**, **RSS feed (`/feed.xml`)**, and additional documentation pages, all served by a concurrent HTTP/1.1 web server written in pure Joyeer.

## Repository Layout

| Path | Purpose |
|---|---|
| `server/` | Pure-Joyeer HTTP/1.1 server (`main.joyeer`, `http.joyeer`, `markdown.joyeer`, `blog.joyeer`, `site.joyeer`) |
| `content/` | Website content: `index.md` (home), `about.md` (top-level page), `blog/` (posts), `assets/` (images/static files) |
| `scripts/sync-specs.py` | Lightweight script to pull only `specs/` from `joyeer-lang/joyeer` (or copy from a local checkout) |
| `deploy/` | Deployment templates (`Dockerfile`, `Caddyfile`, `joyeer-net.service`) |
| `tests/verify_site.py` | End-to-end smoke test suite against a running `joyeer-site` binary |
| `project.toml` | Fern project manifest (`joyeer.site`) |

## Quick Start

### 1. Sync `specs/`

Pull only `specs/` from `joyeer-lang/joyeer` (shallow sparse checkout, no full compiler clone required):

```bash
python3 scripts/sync-specs.py
```

Or copy from an existing local `joyeer-lang/joyeer` checkout:

```bash
python3 scripts/sync-specs.py --from-local ../joyeer-lang
```

*(You can also skip syncing locally and pass `--specs ../joyeer-lang/specs` directly to the server.)*

### 2. Build and Run

With `fern`:

```bash
fern run --compiler <path-to-joyeer> -- --port 8080
```

Or directly with `joyeer`:

```bash
joyeer --module-name joyeer.site -O2 -o dist/joyeer-site -- \
  server/main.joyeer \
  server/http.joyeer \
  server/markdown.joyeer \
  server/blog.joyeer \
  server/site.joyeer

./dist/joyeer-site --port 8080
```

Open <http://127.0.0.1:8080/>.

### 3. Run Smoke Tests

```bash
python3 tests/verify_site.py dist/joyeer-site
```

## Authoring Content

### Writing a Blog Post

Add a new `.md` file under `content/blog/` (for example, `content/blog/2026-12-30-ownership-deep-dive.md`):

```markdown
---
title: Deep Dive into Joyeer Ownership
date: 2026-12-30
author: Joyeer Team
tags: [ownership, compiler]
summary: How borrowing, inout, and consuming work without a GC.
---

# Deep Dive into Joyeer Ownership

Your Markdown content here...
```

- Posts are discovered dynamically and sorted **newest first** by `date` (falling back to a `YYYY-MM-DD-` filename prefix).
- Set `draft: true` in front matter to hide an unfinished post from `/blog/`, `/`, and `/feed.xml`.
- Drop images into `content/assets/` and embed them with `![Alt text](/assets/diagram.png)`.

### Adding Other Pages or Sections

- Add `content/<page>.md` (e.g., `content/roadmap.md`) → automatically served at `/roadmap` and linked in the top navigation bar.
- Add `content/<section>/index.md` (e.g., `content/guides/index.md`) → automatically served at `/guides/` and linked in the top navigation bar.

## Configuration

CLI flags override environment variables, which override defaults:

| CLI flag | Environment variable | Default | Purpose |
|---|---|---|---|
| `--content dir` | `CONTENT_ROOT` | `content` | Site content directory (`index.md`, `blog/`, `assets/`, extra pages) |
| `--specs dir` | `SPECS_ROOT` | `specs` | Language specification directory (mounted at `/specs/`) |
| `--address ip` | `BIND_ADDRESS` | `127.0.0.1` | IPv4 address to bind (`0.0.0.0` in containers) |
| `--port n` | `PORT`, `WEBSITES_PORT` | `8080` | TCP port (`0` picks an ephemeral port and prints it) |
| `--workers n` | `WORKERS` | `4` | Concurrent worker tasks (`1` to `64`) |
| `--title text` | `SITE_TITLE` | `Joyeer` | Site brand title |
| `--site-url url` | `SITE_URL` | `https://joyeer.net` | Canonical site URL for RSS `<link>` and `<guid>` |
| `--parent-base-url url` | `PARENT_BASE_URL` | `https://github.com/joyeer-lang/joyeer/blob/main` | Rewrites `../path` links inside `/specs/` |
| `--repo-url url` | `REPO_URL` | `https://github.com/joyeer-lang/joyeer` | GitHub link shown in the header |

## URL Routing

| Route | Behavior |
|---|---|
| `/` | Renders `content/index.md` + latest 5 published blog posts |
| `/specs/` & `/specs/<chapter>` | Serves synced `specs/` with chapter sidebar, TOC, and Previous/Next pager |
| `/blog/` | Blog index listing published posts newest-first |
| `/blog/<slug>` | Renders blog post with date/author/tags header, TOC, and Newer/Older pager |
| `/feed.xml` (or `/blog/rss.xml`) | RSS 2.0 feed of published blog posts |
| `/assets/<file>` | Serves static assets (`.png`, `.jpg`, `.webp`, `.gif`, `.svg`, `.ico`, `.css`, `.txt`, `.xml`) |
| `/<page>` | Serves `content/<page>.md` (or redirects legacy top-level spec URLs like `/00-preamble.md` → `/specs/00-preamble.md` with `301`) |
| `/healthz` | `200 OK` (`ok\n`) for container / load-balancer health probes |

## Visitor analytics

HTML pages load the [TelemetryDeck Web SDK](https://docs.telemetrydeck.com/sdk/official-sdk/web-setup/).
Use daily unique visitors rather than page views to estimate audience size.
Identifiers rotate daily, so a returning visitor can count again the next day.
Loopback previews are marked as test traffic. RSS, static files and health
probes do not load the SDK.

## Deploying

See `deploy/Dockerfile` (for Azure Container Apps / App Service) or `deploy/joyeer-net.service` + `deploy/Caddyfile` (for a Linux VM with automatic HTTPS).
