from __future__ import annotations

import urllib.parse
from pathlib import Path

import jinja2

from .fetcher import Leak
from .rss import FeedItem

ORGANIZATION_EMOJIS: dict[str, str] = {
    "private_company": ":office:",
    "public_authority": ":classical_building:",
    "association": ":handshake:",
    "federation": ":medal:",
}
DEFAULT_EMOJI = ":office:"

# Publication types, keyed by the first path segment of the CERT-FR link: (label, emoji, color)
CERT_FR_TYPES: dict[str, tuple[str, str, int]] = {
    "alerte": ("Alert", ":rotating_light:", 0xE74C3C),  # Red
    "avis": ("Advisory", ":shield:", 0x3498DB),  # Blue
    "actualite": ("News", ":newspaper:", 0x95A5A6),  # Grey
    "cti": ("Threat report", ":detective:", 0x9B59B6),  # Purple
    "ioc": ("Indicators of compromise", ":mag:", 0xE67E22),  # Orange
    "dur": ("Hardening guide", ":lock:", 0x2ECC71),  # Green
}
CERT_FR_DEFAULT_TYPE = ("Publication", ":page_facing_up:", 0x95A5A6)

MAX_TITLE_LENGTH = 256  # Discord limit


def render_template(name: str, **context) -> str:
    template_dir = Path(__file__).parent / "templates"
    loader = jinja2.FileSystemLoader(str(template_dir))
    env = jinja2.Environment(loader=loader)
    return env.get_template(name).render(**context)


def format_notification(leak: Leak) -> dict:
    emoji = ORGANIZATION_EMOJIS.get(leak.organization_type, DEFAULT_EMOJI)

    if leak.sensitive:
        color = 0xE74C3C  # Red
    elif leak.status == "claimed":
        color = 0xE67E22  # Orange
    else:
        color = 0x3498DB  # Blue

    encoded_processor = urllib.parse.quote(leak.processor, safe="")
    url = f"https://bonjourlafuite.eu.org/#{encoded_processor}-{leak.date}"

    description = render_template(
        "leak_embed.j2",
        data=leak.data,
        volume=leak.volume,
        sensitive=leak.sensitive,
        status=leak.status,
        subcontractor=leak.subcontractor,
    )

    return {
        "title": f"{emoji} {leak.processor}",
        "url": url,
        "color": color,
        "description": description,
        "footer": {"text": leak.date},
    }


def format_cert_fr_notification(item: FeedItem) -> dict:
    # https://www.cert.cyber.gouv.fr/<type>/<reference>/
    segments = [segment for segment in urllib.parse.urlsplit(item.link).path.split("/") if segment]
    label, emoji, color = CERT_FR_TYPES.get(segments[0] if segments else "", CERT_FR_DEFAULT_TYPE)

    description = render_template(
        "cert_fr_embed.j2",
        description=item.description,
        type=label,
        reference=segments[1] if len(segments) > 1 else None,
    )

    return {
        "title": f"{emoji} {item.title}"[:MAX_TITLE_LENGTH],
        "url": item.link,
        "color": color,
        "description": description,
        "footer": {"text": item.date},
    }
