"""Fetch news texts locally for reproducible runs.

The public repository does not contain full news texts or their titles. This
module downloads them into a local, gitignored JSONL cache so that the rules
baseline or an API model can be run by the user. It identifies itself, sleeps
between requests, and honours the source site's robots.txt.
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests

from .extract import extract_article_text, extract_article_title

USER_AGENT = (
    "UniversityAIAgendaBench/0.1 "
    "(research benchmark; +https://github.com/ashmarev/university-ai-agenda-bench)"
)
ROBOTS_URL = "https://herzen.spb.ru/robots.txt"


def _decode(response: requests.Response) -> str:
    encoding = response.encoding
    if encoding and encoding.lower() == "iso-8859-1":
        encoding = None
    for candidate in (encoding, "utf-8", "cp1251"):
        if not candidate:
            continue
        try:
            return response.content.decode(candidate)
        except (UnicodeDecodeError, LookupError):
            continue
    return response.content.decode("utf-8", errors="replace")


def load_robots(session: requests.Session, url: str = ROBOTS_URL) -> RobotFileParser | None:
    parser = RobotFileParser()
    try:
        response = session.get(url, timeout=20)
        if response.status_code != 200:
            return None
        parser.parse(response.text.splitlines())
        return parser
    except requests.RequestException:
        return None


def _allowed(parser: RobotFileParser | None, url: str) -> bool:
    if parser is None:
        return True
    try:
        return parser.can_fetch(USER_AGENT, url)
    except Exception:
        # A malformed robots.txt must not make the whole run fail closed for a
        # public news page; the user still controls delay and --no-robots.
        return True


def _get(session: requests.Session, url: str, timeout: int, retries: int) -> requests.Response:
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            response = session.get(url, timeout=timeout)
            response.raise_for_status()
            return response
        except requests.RequestException as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"{type(last_error).__name__}: {last_error}")


def _existing_ids(path: Path) -> set[str]:
    done: set[str] = set()
    if not path.exists():
        return done
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("status") == "ok" and row.get("news_id"):
                done.add(str(row["news_id"]))
    return done


def fetch_texts(
    manifest_rows: Iterable[dict[str, str]],
    out_path: str | Path,
    *,
    delay: float = 0.5,
    limit: int = 0,
    timeout: int = 25,
    retries: int = 2,
    respect_robots: bool = True,
    session: requests.Session | None = None,
) -> dict[str, int]:
    """Download and cache texts for ``manifest_rows``.

    Returns counters: ``ok``, ``skipped``, ``errors``, ``blocked``, ``hash_mismatch``.
    """
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    session = session or requests.Session()
    session.headers.update(
        {
            "User-Agent": USER_AGENT,
            "Accept-Language": "ru,en;q=0.8",
        }
    )
    robots = load_robots(session) if respect_robots else None
    done = _existing_ids(path)
    rows = list(manifest_rows)
    if limit:
        rows = rows[:limit]
    counters = {
        "ok": 0,
        "skipped": 0,
        "errors": 0,
        "blocked": 0,
        "hash_mismatch": 0,
    }
    total = len(rows)
    with path.open("a", encoding="utf-8") as handle:
        for position, row in enumerate(rows, start=1):
            news_id = str(row["news_id"])
            url = row["url"]
            if news_id in done:
                counters["skipped"] += 1
                continue
            record: dict[str, str] = {
                "news_id": news_id,
                "url": url,
                "title": "",
                "text": "",
                "sha256": "",
                "fetched_at": "",
                "status": "",
                "snapshot_match": "",
            }
            if respect_robots and not _allowed(robots, url):
                record["status"] = "blocked"
                counters["blocked"] += 1
            else:
                try:
                    response = _get(session, url, timeout, retries)
                    html = _decode(response)
                    title = extract_article_title(html)
                    text = extract_article_text(html)
                    if len(text) < 200:
                        text = title
                    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
                    record.update(
                        {
                            "title": title,
                            "text": text,
                            "sha256": digest,
                            "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                            "status": "ok",
                            "snapshot_match": str(
                                digest == (row.get("text_sha256") or "")
                            ).lower()
                            if row.get("text_sha256")
                            else "",
                        }
                    )
                    counters["ok"] += 1
                    if record["snapshot_match"] == "false":
                        counters["hash_mismatch"] += 1
                except Exception as exc:  # keep going on one failed article
                    record["status"] = f"error: {type(exc).__name__}: {exc}"
                    counters["errors"] += 1
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            handle.flush()
            if delay and position < total:
                time.sleep(delay)
            if position % 20 == 0 or position == total:
                print(
                    f"  {position}/{total}: ok={counters['ok']} "
                    f"skipped={counters['skipped']} errors={counters['errors']} "
                    f"blocked={counters['blocked']}",
                    flush=True,
                )
    return counters
