import json
import re
from functools import lru_cache
from pathlib import Path

SKILLS_FILE = Path(__file__).resolve().parent.parent / "data" / "skills.json"

# A skill must not be glued to other letters or digits (so "java" never matches inside
# "javascript"), must not follow a dot (so the "js" in "node.js" is not "javascript"),
# and must not be followed by + or # (so the "c" in "C++" and "C#" is not "c").
_BEFORE = r"(?<![A-Za-z0-9_.])"
_AFTER_INSENSITIVE = r"(?![A-Za-z0-9_+#])"
_AFTER_SENSITIVE = r"(?![A-Za-z0-9_+#&])"  # also stops the single letter R matching in "R&D"


def _build_matcher(mapping: dict[str, str], flags: int, lowercase_keys: bool, after: str):
    if not mapping:
        return None
    terms = sorted(mapping, key=len, reverse=True)  # longest first: "machine learning" before "ml"
    pattern = _BEFORE + "(?:" + "|".join(re.escape(term) for term in terms) + ")" + after
    return re.compile(pattern, flags), mapping, lowercase_keys


@lru_cache
def _load():
    """Read skills.json once. Returns (matchers, list of canonical skill names)."""
    data = json.loads(SKILLS_FILE.read_text(encoding="utf-8"))
    insensitive: dict[str, str] = {}
    sensitive: dict[str, str] = {}
    names: list[str] = []
    soft: set[str] = set()

    for category, entries in data["categories"].items():
        for entry in entries:
            case_sensitive = entry.startswith("^")
            aliases_only = entry.startswith("~")
            parts = [p.strip() for p in entry.lstrip("^~").split("|") if p.strip()]
            canonical = parts[0].lower()
            if canonical in names:
                raise ValueError(f"Duplicate skill in skills.json: {canonical}")
            names.append(canonical)
            if category == "soft_skills":
                soft.add(canonical)

            target = sensitive if case_sensitive else insensitive
            for term in parts[1:] if aliases_only else parts:
                key = term if case_sensitive else term.lower()
                if target.get(key, canonical) != canonical:
                    raise ValueError(f"Term '{term}' belongs to two skills in skills.json")
                target[key] = canonical

    matchers = [
        _build_matcher(insensitive, re.IGNORECASE, True, _AFTER_INSENSITIVE),
        _build_matcher(sensitive, 0, False, _AFTER_SENSITIVE),
    ]
    
    return [m for m in matchers if m], names, soft


def skill_names() -> list[str]:
    """All canonical skill names the extractor knows."""
    return list(_load()[1])

def is_soft_skill(name: str) -> bool:
    """True for skills like communication or teamwork (the 'soft_skills' group in skills.json)."""
    return name in _load()[2]

def find_skill_positions(text: str) -> dict[str, int]:
    """Map each known skill found in the text to the position of its first mention."""
    first: dict[str, int] = {}
    for regex, mapping, lowercase_keys in _load()[0]:
        for match in regex.finditer(text):
            key = match.group(0).lower() if lowercase_keys else match.group(0)
            canonical = mapping[key]
            if canonical not in first or match.start() < first[canonical]:
                first[canonical] = match.start()
    return first


def extract_skills(text: str) -> list[str]:
    """Return the canonical names of all known skills found in the text, sorted."""
    return sorted(find_skill_positions(text))


def extract_skills_in_order(text: str) -> list[str]:
    """Same skills, but in the order they are first mentioned (earlier usually means more important)."""
    positions = find_skill_positions(text)
    return sorted(positions, key=positions.get)

_YEARS = re.compile(r"(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)\b", re.IGNORECASE)


def extract_experience_years(text: str) -> int | None:
    """Largest number of years mentioned next to the word 'experience', rounded down.
    An approximation: returns None when the resume states no such number (for example a fresher)."""
    best = None
    for match in _YEARS.finditer(text):
        window = text[max(0, match.start() - 40) : match.end() + 40].lower()
        if "experience" not in window:
            continue
        years = int(float(match.group(1)))
        if years > 40:
            continue
        best = years if best is None else max(best, years)
    return best


SECTION_HEADINGS = {
    "summary": {"summary", "professional summary", "profile", "career objective", "objective", "about me"},
    "education": {"education", "academic background", "academics", "education and qualifications"},
    "experience": {
        "experience", "work experience", "professional experience", "employment history",
        "work history", "internships", "internship experience",
    },
    "projects": {"projects", "academic projects", "personal projects", "project work"},
    "skills": {"skills", "technical skills", "key skills", "core competencies", "skills and tools"},
    "certifications": {"certifications", "certificates", "licenses and certifications"},
    "achievements": {"achievements", "awards", "accomplishments", "awards and achievements"},
}


def detect_sections(text: str) -> list[str]:
    """Names of the standard resume sections whose heading appears on a line of its own."""
    found: list[str] = []
    for line in text.split("\n"):
        cleaned = re.sub(r"[^a-z ]", "", line.lower().replace("&", " and "))
        heading = " ".join(cleaned.split())
        if not heading or len(heading.split()) > 5:
            continue
        for name, variants in SECTION_HEADINGS.items():
            if heading in variants and name not in found:
                found.append(name)
    return found