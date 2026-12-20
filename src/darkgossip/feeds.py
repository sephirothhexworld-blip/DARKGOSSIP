from __future__ import annotations

import ipaddress
import json
import socket
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any

MAX_FEED_BYTES = 1_000_000
USER_AGENT = "DARKGOSSIP-ResearchBot/0.1 (+RSS feed reader)"


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _child_text(element: ET.Element, names: set[str]) -> str:
    for child in element:
        if _local_name(child.tag) in names:
            return "".join(child.itertext()).strip()
    return ""


def _entry_link(entry: ET.Element) -> str:
    for child in entry:
        if _local_name(child.tag) != "link":
            continue
        href = child.attrib.get("href")
        if href:
            rel = child.attrib.get("rel", "alternate")
            if rel == "alternate":
                return href.strip()
        if child.text and child.text.strip():
            return child.text.strip()
    return ""


def _date_value(value: str) -> str:
    if not value:
        return ""
    try:
        parsed = parsedate_to_datetime(value)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).isoformat()
    except (TypeError, ValueError, OverflowError):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).isoformat()
        except ValueError:
            return value.strip()


def normalize_link(link: str) -> str:
    parsed = urllib.parse.urlsplit(link.strip())
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
        return ""
    host = parsed.hostname.lower()
    port = parsed.port
    netloc = host if port is None else f"{host}:{port}"
    path = parsed.path.rstrip("/") or "/"
    return urllib.parse.urlunsplit((parsed.scheme.lower(), netloc, path, parsed.query, ""))


def parse_feed(xml_content: bytes | str, feed_url: str, publisher: str = "", accessed_at: str = "") -> list[dict[str, str]]:
    """Parse RSS 2.0 or Atom into attributable candidate records; no fact verification."""
    if isinstance(xml_content, bytes) and len(xml_content) > MAX_FEED_BYTES:
        raise ValueError("Feed exceeds the 1 MB size limit")
    if isinstance(xml_content, str) and len(xml_content.encode("utf-8")) > MAX_FEED_BYTES:
        raise ValueError("Feed exceeds the 1 MB size limit")
    root = ET.fromstring(xml_content)
    root_kind = _local_name(root.tag)
    channel = next((node for node in root if _local_name(node.tag) == "channel"), root)
    feed_title = _child_text(channel, {"title"}) or publisher or urllib.parse.urlsplit(feed_url).hostname or "Unknown publisher"
    entries = [node for node in channel if _local_name(node.tag) in {"item", "entry"}]
    records: list[dict[str, str]] = []
    for entry in entries:
        title = _child_text(entry, {"title"})
        link = _entry_link(entry)
        if not title or not normalize_link(link):
            continue
        summary = _child_text(entry, {"description", "summary", "content", "encoded"})
        published = _child_text(entry, {"pubdate", "published", "updated", "date"})
        records.append({
            "title": title,
            "url": normalize_link(link),
            "publisher": feed_title,
            "published_at": _date_value(published),
            "accessed_at": accessed_at,
            "summary": summary[:2000],
            "feed_url": feed_url,
            "status": "unverified_lead",
        })
    return records


def deduplicate(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep the first occurrence of each normalized URL, preserving input order."""
    seen: set[str] = set()
    unique = []
    for record in records:
        key = normalize_link(str(record.get("url", "")))
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(dict(record, url=key))
    return unique


def _validate_public_https_url(url: str) -> None:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme.lower() != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Feed URLs must be HTTPS URLs without embedded credentials")
    host = parsed.hostname
    if host.lower() == "localhost" or host.lower().endswith((".localhost", ".local")):
        raise ValueError("Local feed hosts are not allowed")
    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(host, parsed.port or 443, type=socket.SOCK_STREAM)}
    except OSError as exc:
        raise ValueError(f"Cannot resolve feed host: {host}") from exc
    if not addresses or any(not ipaddress.ip_address(address).is_global for address in addresses):
        raise ValueError("Feed host must resolve only to public IP addresses")


def fetch_feed(url: str, publisher: str = "", timeout: int = 15) -> list[dict[str, str]]:
    """Fetch one public HTTPS RSS/Atom feed with bounded size and no redirects."""
    _validate_public_https_url(url)

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml"})
    try:
        with opener.open(request, timeout=timeout) as response:
            body = response.read(MAX_FEED_BYTES + 1)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ValueError(f"Could not fetch feed {url}: {exc}") from exc
    if len(body) > MAX_FEED_BYTES:
        raise ValueError(f"Feed exceeds the 1 MB size limit: {url}")
    accessed = datetime.now(timezone.utc).isoformat()
    return parse_feed(body, url, publisher, accessed)


def ingest_config(config_path: str) -> list[dict[str, str]]:
    with open(config_path, encoding="utf-8") as handle:
        config = json.load(handle)
    if not isinstance(config, dict) or not isinstance(config.get("feeds"), list):
        raise ValueError("Feed config must be an object with a feeds array")
    collected = []
    for item in config["feeds"]:
        if not isinstance(item, dict) or not isinstance(item.get("url"), str):
            raise ValueError("Each feed entry needs a URL")
        collected.extend(fetch_feed(item["url"], str(item.get("publisher", ""))))
    return deduplicate(collected)
