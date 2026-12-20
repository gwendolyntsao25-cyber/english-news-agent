from datetime import date, datetime, timezone
from pathlib import Path
import json
import pytest
from pipeline.news.rss import Candidate, category_for_date, rank_candidates
from pipeline.schemas import DailyContent
from pipeline.main import sample_mode

def test_weekday_category_uses_taiwan_week_order():
    assert category_for_date(date(2026, 12, 14)).name == "Business & Economy"
    assert category_for_date(date(2026, 12, 17)).name == "Technology"
    assert category_for_date(date(2026, 12, 20)).name == "Entertainment"

def test_rank_prefers_recent_and_informative():
    now = datetime(2026, 12, 17, tzinfo=timezone.utc)
    old = Candidate("Old", "https://example.com/a", "A", datetime(2026,12,10,tzinfo=timezone.utc), "short")
    recent = Candidate("Recent", "https://example.com/b", "B", datetime(2026,12,17,tzinfo=timezone.utc), "useful details " * 30)
    assert rank_candidates([old, recent], now)[0] == recent

def test_rss_parser_deduplicates_and_rejects_invalid_links():
    from pipeline.news.rss import fetch_candidates
    class Response:
        text = '''<?xml version="1.0"?><rss version="2.0"><channel>
        <item><title>Useful report</title><link>https://news.example/story</link><description>Details</description></item>
        <item><title>Duplicate</title><link>https://news.example/story</link></item>
        <item><title>Bad link</title><link>javascript:alert(1)</link></item>
        <item><title>Video: highlights</title><link>https://news.example/video</link></item>
        </channel></rss>'''
        def raise_for_status(self): pass
    class Client:
        def get(self, url): return Response()
    results = fetch_candidates("technology", Client())
    assert len(results) == 1
    assert results[0].title == "Useful report"

def test_rss_parser_handles_empty_results():
    from pipeline.news.rss import fetch_candidates
    class Response:
        text = '<rss version="2.0"><channel></channel></rss>'
        def raise_for_status(self): pass
    class Client:
        def get(self, url): return Response()
    assert fetch_candidates("empty", Client()) == []

def test_google_news_wrapper_resolves_to_publisher_url():
    import httpx
    from pipeline.news.resolve import resolve_google_news_url
    html = '<div data-n-a-id="sample-id" data-n-a-ts="12345" data-n-a-sg="signature"></div>'
    rpc_row = ["wrb.fr", "Fbv4je", json.dumps(["garturlres", "https://publisher.example/news/story"]), None, None, None, "generic"]
    rpc = ")]}'\n\n" + json.dumps([rpc_row])
    def handler(request):
        if request.method == "GET": return httpx.Response(200, text=html)
        assert request.url.host == "news.google.com"
        return httpx.Response(200, text=rpc)
    client = httpx.Client(transport=httpx.MockTransport(handler))
    link = "https://news.google.com/rss/articles/sample-id?oc=5"
    assert resolve_google_news_url(link, client) == "https://publisher.example/news/story"
    client.close()

def test_non_google_news_links_pass_through_unchanged():
    from pipeline.news.resolve import resolve_google_news_url
    url = "https://publisher.example/news/story"
    assert resolve_google_news_url(url) == url

def test_sample_data_validates_and_has_five_words():
    content = sample_mode()
    assert content.content_type == "sample"
    assert len(content.vocabularies) == 5

def test_summary_sentence_count_is_validated():
    raw = sample_mode().model_dump()
    raw["summary_en"] = "Only one sentence."
    with pytest.raises(ValueError): DailyContent.model_validate(raw)

def test_missing_definition_is_rejected():
    raw = sample_mode().model_dump()
    raw["vocabularies"][0]["definition"] = " "
    with pytest.raises(ValueError): DailyContent.model_validate(raw)

def test_missing_article_url_is_rejected():
    raw = sample_mode().model_dump()
    raw["article"]["url"] = ""
    with pytest.raises(ValueError): DailyContent.model_validate(raw)

def test_missing_credentials_fail_before_network(monkeypatch):
    monkeypatch.delenv("OPENAIAPIKEY", raising=False)
    from pipeline.llm.generate import generate_content
    with pytest.raises(RuntimeError, match="OPENAIAPIKEY"):
        generate_content({}, date(2026,12,17), category_for_date(date(2026,12,17)))

def test_empty_tts_text_is_rejected():
    from pipeline.tts import synthesize
    with pytest.raises(ValueError, match="empty"):
        synthesize(" ", "unused.mp3")

def test_missing_tts_credentials_fail_gracefully(monkeypatch):
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
    from pipeline.tts import synthesize
    with pytest.raises(RuntimeError, match="GOOGLE_APPLICATION_CREDENTIALS"):
        synthesize("Example sentence.", "unused.mp3")

def test_llm_request_preserves_complete_source_article(monkeypatch):
    from types import SimpleNamespace
    import pipeline.llm.generate as llm
    monkeypatch.setenv("OPENAIAPIKEY", "test-key")
    article = {"title":"Source story", "publisher":"Example", "url":"https://example.com/story", "published_at":"", "content":"Complete source article text. " * 100, "availability":"Full article", "source_text":"Publisher article text", "availability_type":"full_article"}
    response_data = sample_mode().model_dump(mode="json")
    response_data["content_type"] = "full_article"
    response_data["article"] = {"title":article["title"], "publisher":article["publisher"], "url":article["url"]}
    response_data["translation_zh_tw"] = "完整文章翻譯。"
    captured = {}
    class FakeClient:
        class chat:
            class completions:
                @staticmethod
                def create(**kwargs):
                    captured.update(kwargs)
                    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(response_data, ensure_ascii=False)))])
    monkeypatch.setattr(llm, "OpenAI", lambda **kwargs: FakeClient())
    result = llm.generate_content(article, date(2026,12,17), category_for_date(date(2026,12,17)))
    assert result.article["content"] == article["content"]
    assert result.translation_zh_tw == "完整文章翻譯。"
    assert "Translate the complete article.content" in captured["messages"][1]["content"]

def test_tts_splits_long_text_under_provider_byte_limit():
    from pipeline.tts import _split_text
    text = "news " * 2500
    chunks = _split_text(text, max_bytes=4500)
    assert all(len(chunk.encode("utf-8")) <= 4500 for chunk in chunks)
    assert " ".join(chunks).split() == text.split()
