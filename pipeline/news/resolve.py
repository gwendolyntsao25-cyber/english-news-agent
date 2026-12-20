"""Resolve Google News RSS wrappers to publisher URLs without bypassing access controls."""
import json
import re
from urllib.parse import quote, urlparse

import httpx

GOOGLE_NEWS_HOSTS = {"news.google.com", "www.news.google.com"}
USER_AGENT = "EnglishNewsLearningAssistant/1.0 (personal learning)"

def resolve_google_news_url(url, client=None):
    parsed = urlparse(url)
    if parsed.hostname not in GOOGLE_NEWS_HOSTS or "/rss/articles/" not in parsed.path:
        return url
    article_id = parsed.path.rstrip("/").split("/")[-1]
    own = client is None
    client = client or httpx.Client(timeout=15, follow_redirects=True, headers={"User-Agent": USER_AGENT})
    try:
        page = client.get(f"https://news.google.com/rss/articles/{quote(article_id, safe='-_.~')}")
        page.raise_for_status()
        signature = re.search(r'data-n-a-sg="([^"]+)"', page.text)
        timestamp = re.search(r'data-n-a-ts="([^"]+)"', page.text)
        returned_id = re.search(r'data-n-a-id="([^"]+)"', page.text)
        if not signature or not timestamp or not returned_id:
            return None
        request_data = [
            "garturlreq",
            [["X", "X", ["X", "X"], None, None, 1, 1, "US:en", None, 1, None, None, None, None, None, 0, 1], "X", "X", 1, [1, 1, 1], 1, 1, None, 0, 0, None, 0],
            returned_id.group(1), int(timestamp.group(1)), signature.group(1),
        ]
        inner = json.dumps(request_data, separators=(",", ":"))
        body = json.dumps([[ ["Fbv4je", inner, None, "generic"] ]], separators=(",", ":"))
        response = client.post(
            "https://news.google.com/_/DotsSplashUi/data/batchexecute?rpcids=Fbv4je",
            data={"f.req": body},
            headers={"Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"},
        )
        response.raise_for_status()
        raw = response.text.lstrip()
        if raw.startswith(")]}'"):
            raw = raw.split("\n", 1)[-1]
        start = raw.find("[")
        if start < 0:
            return None
        rows = json.loads(raw[start:])
        def find_row(value):
            if isinstance(value, list):
                if len(value) > 2 and value[0] == "wrb.fr" and value[1] == "Fbv4je":
                    return value
                for item in value:
                    found = find_row(item)
                    if found is not None:
                        return found
            return None
        row = find_row(rows)
        if row is None or not row[2]:
            return None
        decoded = json.loads(row[2])
        publisher_url = decoded[1]
        publisher = urlparse(publisher_url)
        if publisher.scheme not in ("http", "https") or publisher.hostname in GOOGLE_NEWS_HOSTS:
            return None
        return publisher_url
    except (httpx.HTTPError, ValueError, TypeError, KeyError, IndexError, AttributeError):
        return None
    finally:
        if own:
            client.close()
