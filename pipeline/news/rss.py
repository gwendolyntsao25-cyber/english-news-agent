from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from urllib.parse import quote_plus
from zoneinfo import ZoneInfo
import feedparser, httpx
from pipeline.config import CATEGORIES, MAX_CANDIDATES, TIMEZONE

@dataclass
class Candidate:
    title: str
    url: str
    publisher: str
    published: datetime | None
    description: str
    google_news_url: str | None = None
    rss_content: str = ""

def category_for_date(day=None):
    day = day or datetime.now(ZoneInfo(TIMEZONE)).date()
    return CATEGORIES[day.weekday()]

def rss_url(query):
    return "https://news.google.com/rss/search?q=" + quote_plus(query) + "&hl=en-US&gl=US&ceid=US:en"

def fetch_candidates(query, client=None):
    own = client is None
    client = client or httpx.Client(timeout=15, follow_redirects=True, headers={"User-Agent": "EnglishNewsLearningAssistant/1.0"})
    try:
        response = client.get(rss_url(query)); response.raise_for_status()
        parsed = feedparser.parse(response.text)
    finally:
        if own: client.close()
    candidates, seen = [], set()
    for entry in parsed.entries:
        url = entry.get("link", "")
        if not url.startswith(("http://", "https://")) or url in seen: continue
        title = entry.get("title", "")
        title_lower = title.lower()
        if not title or any(word in title_lower for word in ("watch video", "video: ", "full video", "video highlights")): continue
        if any(term in title_lower for term in ("sponsored", "paid promotion", "advertisement", "press release")): continue
        seen.add(url)
        published = None
        if entry.get("published_parsed"):
            published = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
        publisher = (entry.get("source") or {}).get("title", "Google News")
        # Google News often supplies a short description; preserve any explicit
        # content:encoded payload too, but never treat a summary as the article.
        content_parts = entry.get("content") or []
        rss_content = "\n".join(part.get("value", "") for part in content_parts)
        candidates.append(Candidate(title, url, publisher, published, entry.get("summary", ""), url, rss_content))
        if len(candidates) >= MAX_CANDIDATES: break
    return candidates

def rank_candidates(candidates, now=None, query=None):
    now = now or datetime.now(timezone.utc)
    terms = [term.lower() for term in (query or "").split() if len(term) > 3]
    def score(item):
        age = (now - item.published).total_seconds() / 3600 if item.published else 9999
        recency = 2 if age <= 24 else 1 if age <= 168 else 0
        detail = min(len(item.description), 1500) / 1500
        text = (item.title + " " + item.description).lower()
        relevance = sum(term in text for term in terms)
        return (recency, relevance, detail, len(item.title))
    return sorted(candidates, key=score, reverse=True)
