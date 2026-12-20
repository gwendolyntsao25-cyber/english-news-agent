import argparse, json, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo
from pipeline.config import TIMEZONE
from pipeline.news.rss import category_for_date, fetch_candidates, rank_candidates
from pipeline.news.resolve import resolve_google_news_url
from pipeline.schemas import DailyContent
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "frontend" / "public" / "data"
SAMPLE = ROOT / "frontend" / "public" / "sample" / "daily.json"
load_dotenv(ROOT / ".env")

def sample_mode():
    payload = json.loads(SAMPLE.read_text(encoding="utf-8"))
    local_day = datetime.now(ZoneInfo(TIMEZONE)).date()
    category = category_for_date(local_day)
    payload["date"] = local_day.isoformat()
    payload["weekday"] = local_day.strftime("%A")
    payload["category"] = category.name
    return DailyContent.model_validate(payload)

def generate(force=False, mock=False, with_audio=True):
    day = datetime.now(ZoneInfo(TIMEZONE)).date()
    PUBLIC.mkdir(parents=True, exist_ok=True)
    path = PUBLIC / "daily.json"
    if path.exists() and not force:
        try:
            old = DailyContent.model_validate_json(path.read_text(encoding="utf-8"))
            if old.date == day.isoformat() and old.content_type != "sample": print("Today's content already exists; skipping paid generation."); return old
        except Exception: pass
    if mock:
        content = sample_mode()
    else:
        from pipeline.llm.generate import generate_content
        category = category_for_date(day)
        now = datetime.now(timezone.utc)
        candidates = fetch_candidates(category.query + " when:1d")
        candidates = [item for item in candidates if item.published is None or now - item.published <= timedelta(hours=24)]
        if not candidates:
            candidates = fetch_candidates(category.query + " when:7d")
        candidates = [item for item in candidates if item.published is None or now - item.published <= timedelta(days=7)]
        candidates = rank_candidates(candidates, now, category.query)
        if not candidates: raise RuntimeError("Google News RSS returned no eligible articles")
        candidate = next((item for item in candidates if item.description.strip()), candidates[0])
        resolved_url = resolve_google_news_url(candidate.url)
        if resolved_url:
            candidate.url = resolved_url
        article = {"title":candidate.title,"description":candidate.description,"publisher":candidate.publisher,"url":candidate.url,"google_news_url":candidate.google_news_url,"published_at":candidate.published.isoformat() if candidate.published else "","content":"","availability":"RSS title and summary","source_text":"RSS feed","availability_type":"learning_brief"}
        content = generate_content(article, day, category)
        content.article["availability"] = article["availability"]
        content.article["source_text"] = article["source_text"]
        content.date = day.isoformat()
        content.weekday = day.strftime("%A")
        content.category = category.name
        content.content_type = "learning_brief"
    for word in content.vocabularies:
        word.cambridge_url = f"https://dictionary.cambridge.org/dictionary/english/{quote(word.word.lower(), safe='')}"
    content_json = content.model_dump(mode="json")
    tmp = path.with_suffix(".json.tmp"); tmp.write_text(json.dumps(content_json, ensure_ascii=False, indent=2), encoding="utf-8"); tmp.replace(path)
    audio_paths = (PUBLIC / "summary.mp3", PUBLIC / "dialogue.mp3")
    for audio_path in audio_paths:
        audio_path.unlink(missing_ok=True)
    if with_audio and not mock:
        try:
            from pipeline.tts import synthesize
            synthesize(content.summary_en, PUBLIC / "summary.mp3")
            synthesize(content.dialogue_en, PUBLIC / "dialogue.mp3")
            content.audio = {"summary":"summary.mp3","dialogue":"dialogue.mp3"}
            tmp.write_text(json.dumps(content.model_dump(mode="json"), ensure_ascii=False, indent=2), encoding="utf-8"); tmp.replace(path)
        except Exception as exc:
            for audio_path in audio_paths:
                audio_path.unlink(missing_ok=True)
            print(f"Audio generation unavailable: {exc}", file=sys.stderr)
    print(f"Generated {path} ({content.content_type})")
    return content

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate today's English news learning content")
    parser.add_argument("--mock", action="store_true", help="Write clearly labeled sample content without API calls")
    parser.add_argument("--force", action="store_true", help="Regenerate even if today's content exists")
    parser.add_argument("--no-audio", action="store_true", help="Skip Google Cloud TTS")
    args = parser.parse_args()
    try: generate(force=args.force, mock=args.mock, with_audio=not args.no_audio)
    except Exception as exc: print(f"Generation failed: {exc}", file=sys.stderr); raise SystemExit(1)
