import httpx
import trafilatura
from urllib.parse import urlparse


def domain_is_allowed(url, configured_domains=None):
    """Require an explicit publisher-domain allowlist entry for full-text use.

    Entries should only be added after reviewing the publisher's terms/license
    for full-text extraction, storage, and display.
    """
    configured_domains = configured_domains if configured_domains is not None else []
    host = (urlparse(url).hostname or "").lower().rstrip(".")
    for domain in configured_domains:
        domain = domain.strip().lower().lstrip(".").rstrip(".")
        if domain and (host == domain or host.endswith("." + domain)):
            return True
    return False

def extract_article(url, client=None):
    own = client is None
    client = client or httpx.Client(timeout=20, follow_redirects=True, headers={"User-Agent": "EnglishNewsLearningAssistant/1.0 (personal learning)"})
    try:
        response = client.get(url); response.raise_for_status()
        # Do not bypass access controls; extraction only processes the page returned by the publisher.
        return trafilatura.extract(response.text, include_comments=False, include_tables=False)
    except (httpx.HTTPError, ValueError):
        return None
    finally:
        if own: client.close()


def extract_rss_body(html):
    """Extract readable text from an explicitly supplied RSS article body."""
    return trafilatura.extract(html or "", include_comments=False, include_tables=False)
