from __future__ import annotations

import asyncio
import logging
import os
import sys

from . import monitor, rss
from .formatter import format_cert_fr_notification

BONJOUR_LA_FUITE_WEBHOOK_ENV = "BONJOUR_LA_FUITE_WEBHOOK_URL"

# Value declared in the Dockerfile for documentation, equivalent to an unset variable
EXAMPLE_WEBHOOK_URL = "https://discord.com/api/webhooks/..."

RSS_SOURCES = [
    rss.RssSource(
        name="CERT-FR",
        url="https://cert.cyber.gouv.fr/feed/",
        webhook_env="CERT_FR_WEBHOOK_URL",
        format_item=format_cert_fr_notification,
    ),
]


def read_webhook_url(name: str) -> str:
    webhook_url = os.getenv(name, "").strip()
    return "" if webhook_url == EXAMPLE_WEBHOOK_URL else webhook_url


async def run_monitors(leak_webhook_url: str, rss_webhooks: list[tuple[rss.RssSource, str]], poll_interval: int) -> None:
    monitors = [rss.run(source, webhook_url, poll_interval) for source, webhook_url in rss_webhooks]
    if leak_webhook_url:
        monitors.append(monitor.run(leak_webhook_url, poll_interval))
    await asyncio.gather(*monitors)


def main() -> None:
    leak_webhook_url = read_webhook_url(BONJOUR_LA_FUITE_WEBHOOK_ENV)
    rss_webhooks = [(source, url) for source in RSS_SOURCES if (url := read_webhook_url(source.webhook_env))]
    if not leak_webhook_url and not rss_webhooks:
        names = ", ".join([BONJOUR_LA_FUITE_WEBHOOK_ENV, *(source.webhook_env for source in RSS_SOURCES)])
        print(f"Error: at least one webhook environment variable is required: {names}")
        sys.exit(1)

    poll_interval_str = os.getenv("POLL_INTERVAL", "3600")
    try:
        poll_interval = int(poll_interval_str)
    except ValueError:
        print(f"Error: POLL_INTERVAL must be an integer, got '{poll_interval_str}'")
        sys.exit(1)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    asyncio.run(run_monitors(leak_webhook_url, rss_webhooks, poll_interval))


if __name__ == "__main__":
    main()
