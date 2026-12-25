import json
import random
from functools import lru_cache
from pathlib import Path

from app.models import INTERVIEW_TYPES

BANK_FILE = Path(__file__).resolve().parent.parent / "data" / "question_bank.json"
DIFFICULTIES = ("easy", "medium", "hard")
BANK_TYPES = tuple(t for t in INTERVIEW_TYPES if t != "mixed")  # "mixed" is built from the others
MIXED_ORDER = ("technical", "hr", "behavioral", "situational")


def _key(text: str) -> str:
    return " ".join(text.lower().split())


@lru_cache
def _load() -> dict:
    """Read question_bank.json once and check it is well formed."""
    data = json.loads(BANK_FILE.read_text(encoding="utf-8"))
    seen: set[str] = set()

    def check(entries, label):
        for entry in entries:
            if len(entry) != 2 or entry[0] not in DIFFICULTIES or not entry[1].strip():
                raise ValueError(f"Bad question in {label}: {entry}")
            if _key(entry[1]) in seen:
                raise ValueError(f"Duplicate question in {label}: {entry[1]}")
            seen.add(_key(entry[1]))

    for interview_type in BANK_TYPES:
        check(data["types"][interview_type], interview_type)
    for skill, entries in data["skills"].items():
        check(entries, skill)
    return data


def bank_skills() -> list[str]:
    """Skill names that have their own questions."""
    return sorted(_load()["skills"])


def _make(entries, interview_type, skill=None):
    return [
        {"text": text, "type": interview_type, "difficulty": difficulty, "skill": skill, "source": "bank"}
        for difficulty, text in entries
    ]


def _closest_first(questions: list[dict], difficulty: str | None, rng: random.Random) -> list[dict]:
    """Random order, then the questions closest to the wanted difficulty first."""
    questions = list(questions)
    rng.shuffle(questions)
    if difficulty:
        wanted = DIFFICULTIES.index(difficulty)
        questions.sort(key=lambda q: abs(DIFFICULTIES.index(q["difficulty"]) - wanted))  # stable sort
    return questions


def _queue(interview_type: str, skills: list[str], difficulty: str | None, rng: random.Random) -> list[dict]:
    """All candidate questions for one type, best first."""
    data = _load()
    general = _closest_first(_make(data["types"][interview_type], interview_type), difficulty, rng)
    if interview_type != "technical":
        return general

    # Technical: take turns between the candidate's skills first, then the general questions.
    pools = [
        _closest_first(_make(data["skills"][skill], "technical", skill), difficulty, rng)
        for skill in skills
        if skill in data["skills"]
    ]
    ordered: list[dict] = []
    while any(pools):
        for pool in pools:
            if pool:
                ordered.append(pool.pop(0))
    return ordered + general


def pick_questions(
    interview_type: str,
    count: int,
    *,
    difficulty: str | None = None,
    skills: list[str] | None = None,
    exclude: list[str] | None = None,
    seed: int | None = None,
) -> list[dict]:
    """Choose up to `count` different questions from the built-in bank.

    interview_type: technical, hr, behavioral, situational or mixed.
    difficulty:     easy, medium or hard; the closest available questions are used when there are too few.
    skills:         skill names (as in skills.json) that technical questions should come from.
    exclude:        question texts that were already asked and must not be repeated.
    """
    if interview_type not in INTERVIEW_TYPES:
        raise ValueError(f"Unknown interview type: {interview_type}")
    if difficulty is not None and difficulty not in DIFFICULTIES:
        raise ValueError(f"Unknown difficulty: {difficulty}")
    if count < 1:
        raise ValueError("count must be at least 1")

    rng = random.Random(seed)
    clean_skills = list(dict.fromkeys(skill.lower() for skill in (skills or [])))
    types = MIXED_ORDER if interview_type == "mixed" else (interview_type,)
    queues = [_queue(t, clean_skills, difficulty, rng) for t in types]

    used = {_key(text) for text in (exclude or [])}
    chosen: list[dict] = []
    while len(chosen) < count and any(queues):
        for queue in queues:
            while queue and _key(queue[0]["text"]) in used:
                queue.pop(0)
            if queue and len(chosen) < count:
                question = queue.pop(0)
                used.add(_key(question["text"]))
                chosen.append(question)
    return chosen