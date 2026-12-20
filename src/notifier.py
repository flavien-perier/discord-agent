from __future__ import annotations

import asyncio
import logging

import aiohttp

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 5
DEFAULT_RETRY_DELAY = 5.0


def retry_delay(response: aiohttp.ClientResponse) -> float:
    try:
        return float(response.headers["Retry-After"])
    except (KeyError, ValueError):
        return DEFAULT_RETRY_DELAY


async def send_notification(webhook_url: str, payload: dict, session: aiohttp.ClientSession) -> None:
    try:
        for attempt in range(1, MAX_ATTEMPTS + 1):
            async with session.post(webhook_url, json={"embeds": [payload]}) as response:
                if 200 <= response.status < 300:
                    return
                if response.status != 429 or attempt == MAX_ATTEMPTS:
                    text = await response.text()
                    logger.warning(f"Webhook request failed with status {response.status}: {text}")
                    return
                delay = retry_delay(response)
            logger.info(f"Rate limited by the webhook, retrying in {delay}s")
            await asyncio.sleep(delay)
    except Exception as e:
        logger.warning(f"Error sending notification: {e}")
