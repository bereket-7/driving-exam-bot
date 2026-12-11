import json
import random
from dataclasses import dataclass
from functools import lru_cache

from bot.config import config


@dataclass(frozen=True)
class Question:
    id: str
    category: str
    image: str
    question: str
    options: list[str]
    answer: int
    explanation: str


@lru_cache
def load_bank() -> tuple[list[Question], dict[str, str], dict[str, str]]:
    with open(config.questions_file, encoding="utf-8") as f:
        data = json.load(f)
    qs = [
        Question(
            id=q["id"],
            category=q["category"],
            image=q.get("image", ""),
            question=q["am"]["question"],
            options=q["am"]["options"],
            answer=q["am"]["answer"],
            explanation=q["am"]["explanation"],
        )
        for q in data["questions"]
    ]
    return qs, data["categories"]["am"], data["categories"]["en"]


def all_questions() -> list[Question]:
    return load_bank()[0]


def category_names(lang: str) -> dict[str, str]:
    return load_bank()[1] if lang == "am" else load_bank()[2]


def by_category(category: str) -> list[Question]:
    return [q for q in all_questions() if q.category == category]


def ids_by_category(category: str | None) -> list[str]:
    qs = all_questions() if category is None else by_category(category)
    return [q.id for q in qs]


def by_ids(ids: list[str]) -> list[Question]:
    order = {qid: i for i, qid in enumerate(ids)}
    qs = [q for q in all_questions() if q.id in order]
    return sorted(qs, key=lambda q: order[q.id])


def shuffle_ids(ids: list[str]) -> list[str]:
    ids = list(ids)
    random.shuffle(ids)
    return ids
