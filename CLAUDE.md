# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Discord bot that watches the [bonjour-la-fuite](https://bonjourlafuite.eu.org/) data breach registry and RSS feeds (currently [CERT-FR](https://cert.cyber.gouv.fr/feed/)), and posts an embed to a Discord webhook for each new publication. Each source has its own webhook. It only sends webhook requests; there is no Discord gateway connection or bot token.

## Commands

```sh
pip install -r requirements.txt

# Run from the repository root, as a module (src uses relative imports, so `python src/main.py` fails)
BONJOUR_LA_FUITE_WEBHOOK_URL=https://discord.com/api/webhooks/... POLL_INTERVAL=60 python -m src.main

docker build -t discord-agent .
```

At least one of `BONJOUR_LA_FUITE_WEBHOOK_URL` and `CERT_FR_WEBHOOK_URL` is required; a source without a webhook is not started. `POLL_INTERVAL` is in seconds (default 3600).

The Dockerfile declares every variable with an example value. `EXAMPLE_WEBHOOK_URL` in `main.py` must stay identical to it, because that value is treated as unset.

There are no tests and no linter configuration.

## Architecture

`main.py` starts one independent polling loop per configured source.

### bonjour-la-fuite

Leaks are detected from the registry's git history, not by scraping the website. `fetcher.py` calls the GitLab API of the `aeris/bonjour-la-fuite` project on framagit.org, where each leak is a YAML file under `leaks/`.

Each poll cycle in `monitor.py`:

1. Lists commits on `main` (newest first) back to `last_seen_sha`.
2. Goes through the new commits oldest first and reads each diff, keeping only files *added* under `leaks/`. Edits, renames and deletions never notify.
3. Fetches each file's content from the current `main` (not from the commit that added it) and parses it into a `Leak`.
4. Builds the embed with `formatter.py` (description from `templates/leak_embed.j2`) and posts it with `notifier.py`.

To expose a new YAML field, update the `Leak` dataclass, `parse_leak`, the `template.render` call in `format_notification`, and the template.

### RSS feeds

`rss.py` is generic (RSS 2.0 only, not Atom): it parses the feed into `FeedItem`s and notifies items whose `guid` has not been seen since startup. A changed item with a known `guid` (CERT-FR's `[MàJ]` updates) does not notify, like edits to a leak file.

To add a feed, append an `RssSource` to `RSS_SOURCES` in `main.py`, with a formatter in `formatter.py` and its template, then declare its variable in the Dockerfile and README.

### State and failure behavior

State is only in memory for every source. For RSS, a failed initial fetch is retried at the next cycle, and an item is marked as seen before it is sent, so it is never sent twice. `notifier.py` retries rate-limited (429) posts; other failed posts are only logged.

For bonjour-la-fuite:

- `last_seen_sha` lives only in memory and starts at the current HEAD, so leaks published while the bot is down are never notified, and nothing is sent at startup.
- The initial commit fetch is outside the `try`: if it fails, the process exits and relies on the container's restart policy.
- An exception during a cycle leaves `last_seen_sha` unchanged, so the whole range is retried and leaks already sent in that cycle are sent again.
- Failures on a single leak file or webhook post are only logged, and that leak is not retried.

## Release

GitHub Actions build and push multi-arch images (amd64, arm64) to `flavienperier/discord-agent` on Docker Hub:

- Pushes to `main` **and pull requests targeting it** publish `commit-<sha>` and overwrite `latest`.
- A git tag matching `*.*.*` publishes an image with that tag.
- A weekly cron rebuilds `latest`.
