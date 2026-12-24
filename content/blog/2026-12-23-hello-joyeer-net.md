---
title: Hello, joyeer.net
date: 2026-12-23
author: Joyeer Team
tags: [announcement, web]
summary: Launching the dedicated joyeer.net repository for the Joyeer language specification, engineering blog, and documentation — still served by pure Joyeer.
---

# Hello, joyeer.net

`joyeer.net` now lives in its own repository at
[joyeer-lang/joyeer.net](https://github.com/joyeer-lang/joyeer.net).

Previously, `joyeer.net` ran directly from the minimal `example/web-server`
in the main compiler repository and only served the language specification.
Moving the website into its own repository gives us room to publish
engineering blog posts, guides, and project updates while keeping the compiler
repository focused on the language and toolchain.

## What's New

| Section | URL | Source |
|---|---|---|
| Home | `/` | `content/index.md` + recent blog posts |
| Language Spec | `/specs/` | Synced from `joyeer-lang/joyeer` (`specs/`) |
| Blog | `/blog/` | Markdown posts with front matter under `content/blog/` |
| RSS Feed | `/feed.xml` | Automatically generated RSS 2.0 feed |
| Pages & Assets | `/about`, `/assets/...` | Extensible Markdown pages and static assets |

## Still 100% Pure Joyeer

The server itself continues to be written entirely in Joyeer:

- A pool of worker tasks fed through capacity-one channels handles concurrent
  connections without queuing behind busy workers.
- Every request has bounded read and write deadlines.
- Markdown pages (including GFM tables, heading anchors, code fences, and front
  matter) are rendered in linear time with strict HTML escaping and a zero-script
  Content Security Policy.

Stay tuned for upcoming deep dives into the Joyeer compiler, ownership model,
and native UI stack!
