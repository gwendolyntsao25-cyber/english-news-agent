from dataclasses import dataclass

@dataclass(frozen=True)
class Category:
    name: str
    query: str

CATEGORIES = {
    0: Category("Business & Economy", "economy business markets inflation"),
    1: Category("Politics", "government public policy international politics"),
    2: Category("World News", "international affairs global developments"),
    3: Category("Technology", "AI software technology innovation"),
    4: Category("Sports", "international sports major competitions"),
    5: Category("Travel & Culture", "travel culture tourism arts"),
    6: Category("Entertainment", "movies television music entertainment"),
}
TIMEZONE = "Asia/Taipei"
DEFAULT_MODEL = "gpt-4o-mini"
MAX_CANDIDATES = 10
