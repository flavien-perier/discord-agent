from __future__ import annotations

import asyncio
import logging
import xml.etree.ElementTree as ET
from collections.abc import Callable
from dataclasses import dataclass
from email.utils import parsedate_to_datetime

import aiohttp

from .notifier import send_notification

logger = logging.getLogger(__name__)


@dataclass
class FeedItem:
    id: str
    title: str = ""
    link: str = ""
    description: str = ""
    date: str = ""


@dataclass(frozen=True)
class RssSource:
    name: str
    url: str
    webhook_env: str
    format_item: Callable[[FeedItem], dict]


def parse_date(value: str) -> str:
    try:
        return str(parsedate_to_datetime(value).date())
    except ValueError:
        return ""


def parse_feed(content: bytes) -> list[FeedItem]:
    channel = ET.fromstring(content).find("channel")
    if channel is None:
        raise ValueError("Not an RSS 2.0 feed: no <channel> element")

    items = []
    for node in channel.iterfind("item"):
        link = node.findtext("link", "").strip()
        title = node.findtext("title", "").strip()
        items.append(FeedItem(
            id=node.findtext("guid", "").strip() or link or title,
            title=title,
            link=link,
            description=node.findtext("description", "").strip(),
            date=parse_date(node.findtext("pubDate", "")),
        ))
    return items


async def fetch_feed(url: str, session: aiohttp.ClientSession) -> list[FeedItem]:
    async with session.get(url) as response:
        response.raise_for_status()
        return parse_feed(await response.read())


async def run(source: RssSource, webhook_url: str, poll_interval: int) -> None:
    # None until the first successful fetch, whose items are the baseline and are not notified
    seen_ids: set[str] | None = None

    async with aiohttp.ClientSession() as session:
        while True:
            try:
                items = await fetch_feed(source.url, session)

                if seen_ids is None:
                    seen_ids = {item.id for item in items}
                    logger.info(f"{source.name}: initialized with {len(items)} item(s), monitoring started")
                else:
                    new_items = [item for item in items if item.id not in seen_ids]
                    logger.info(f"{source.name}: found {len(new_items)} new item(s)")

                    for item in sorted(new_items, key=lambda item: item.date):
                        seen_ids.add(item.id)
                        await send_notification(webhook_url, source.format_item(item), session)

            except Exception as e:
                logger.error(f"{source.name}: error during poll cycle: {e}")

            await asyncio.sleep(poll_interval)
