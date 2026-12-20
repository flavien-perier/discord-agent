# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Discord bot that watches the [bonjour-la-fuite](https://bonjourlafuite.eu.org/) data breach registry and posts an embed to a Discord webhook for each newly published leak. It only sends webhook requests; there is no Discord gateway connection or bot token.

## Commands

```sh
pip install -r requirements.txt

# Run from the repository root, as a module (src uses relative imports, so `python src/main.py` fails)
BONJOUR_LA_FUITE_WEBHOOK_URL=https://discord.com/api/webhooks/... POLL_INTERVAL=60 python -m src.main

docker build -t discord-agent .
```

`BONJOUR_LA_FUITE_WEBHOOK_URL` is required; `POLL_INTERVAL` is in seconds (default 3600).

There are no tests and no linter configuration.

## Architecture

Leaks are detected from the registry's git history, not by scraping the website. `fetcher.py` calls the GitLab API of the `aeris/bonjour-la-fuite` project on framagit.org, where each leak is a YAML file under `leaks/`.

Each poll cycle in `monitor.py`:

1. Lists commits on `main` (newest first) back to `last_seen_sha`.
2. Goes through the new commits oldest first and reads each diff, keeping only files *added* under `leaks/`. Edits, renames and deletions never notify.
3. Fetches each file's content from the current `main` (not from the commit that added it) and parses it into a `Leak`.
4. Builds the embed with `formatter.py` (description from `templates/leak_embed.j2`) and posts it with `notifier.py`.

To expose a new YAML field, update the `Leak` dataclass, `parse_leak`, the `template.render` call in `format_notification`, and the template.

### State and failure behavior

- `last_seen_sha` lives only in memory and starts at the current HEAD, so leaks published while the bot is down are never notified, and nothing is sent at startup.
- The initial commit fetch is outside the `try`: if it fails, the process exits and relies on the container's restart policy.
- An exception during a cycle leaves `last_seen_sha` unchanged, so the whole range is retried and leaks already sent in that cycle are sent again.
- Failures on a single leak file or webhook post are only logged, and that leak is not retried.

## Release

GitHub Actions build and push multi-arch images (amd64, arm64) to `flavienperier/discord-agent` on Docker Hub:

- Pushes to `main` **and pull requests targeting it** publish `commit-<sha>` and overwrite `latest`.
- A git tag matching `*.*.*` publishes an image with that tag.
- A weekly cron rebuilds `latest`.
