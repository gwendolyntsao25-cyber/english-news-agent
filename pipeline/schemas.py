from typing import Literal
from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator

class VocabularyItem(BaseModel):
    word: str
    part_of_speech: str
    meaning_zh_tw: str
    definition: str
    example: str
    example_zh_tw: str
    cambridge_url: HttpUrl
    @field_validator("word", "part_of_speech", "meaning_zh_tw", "definition", "example", "example_zh_tw")
    @classmethod
    def nonempty(cls, value):
        if not value.strip(): raise ValueError("Field must not be empty")
        return value.strip()

class DailyContent(BaseModel):
    date: str
    weekday: str
    category: str
    article: dict
    summary_en: str
    summary_zh_tw: str
    translation_zh_tw: str
    brief_en: str
    dialogue_en: str
    dialogue_zh_tw: str
    vocabularies: list[VocabularyItem] = Field(min_length=5, max_length=5)
    content_type: Literal["full_article", "learning_brief", "sample"]
    audio: dict = Field(default_factory=dict)
    @field_validator("translation_zh_tw")
    @classmethod
    def translation_nonempty(cls, value):
        if not value.strip(): raise ValueError("translation_zh_tw must not be empty")
        return value.strip()
    @field_validator("brief_en")
    @classmethod
    def brief_nonempty(cls, value):
        if not value.strip(): raise ValueError("brief_en must not be empty")
        return value.strip()
    @field_validator("dialogue_en", "dialogue_zh_tw")
    @classmethod
    def dialogue_nonempty(cls, value):
        if not value.strip(): raise ValueError("Dialogue fields must not be empty")
        return value.strip()
    @field_validator("article")
    @classmethod
    def article_url_required(cls, value):
        from urllib.parse import urlparse
        if not value.get("url") or urlparse(value["url"]).scheme not in ("http", "https"):
            raise ValueError("article.url must be a valid HTTP URL")
        return value
    @field_validator("summary_en")
    @classmethod
    def summary_length(cls, value):
        import re
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", value.strip()) if s]
        if not 2 <= len(sentences) <= 3:
            raise ValueError("English summary must contain 2–3 sentences")
        return value.strip()
