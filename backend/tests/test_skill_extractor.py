from app.services.skill_extractor import (
    detect_sections,
    extract_experience_years,
    extract_skills,
    extract_skills_in_order,
    is_soft_skill,
    skill_names,
)

def test_java_does_not_match_javascript():
    assert extract_skills("Built apps in JavaScript.") == ["javascript"]
    assert extract_skills("Wrote Java services") == ["java"]


def test_symbols_in_skill_names():
    assert extract_skills("Experienced in C++, C# and .NET.") == [".net", "c#", "c++"]


def test_aliases_return_canonical_names():
    assert extract_skills("JS, ML and NLP projects") == [
        "javascript",
        "machine learning",
        "natural language processing",
    ]


def test_case_and_punctuation_do_not_matter():
    assert extract_skills("python, SQL; (Docker). PANDAS!") == ["docker", "pandas", "python", "sql"]


def test_nodejs_is_not_javascript():
    assert extract_skills("Node.js and React.js") == ["node.js", "react"]


def test_single_letter_skills():
    assert extract_skills("Worked in R&D on hardware") == []
    assert extract_skills("Used R for statistics") == ["r", "statistics"]
    assert extract_skills("C programming and C#") == ["c", "c#"]


def test_common_words_are_not_skills():
    assert extract_skills("We aim to excel at teamwork") == ["teamwork"]
    assert extract_skills("Advanced Excel and MS Excel") == ["excel"]
    assert extract_skills("Let's go ahead") == []
    assert extract_skills("Backend in Golang") == ["go"]


def test_experience_years():
    assert extract_experience_years("5+ years of experience in testing") == 5
    assert extract_experience_years("Over 3 yrs experience in sales") == 3
    assert extract_experience_years("1 year of experience in Java and 3 years experience in Python") == 3
    assert extract_experience_years("1.5 years of experience") == 1
    assert extract_experience_years("Studied for 4 years at a college") is None
    assert extract_experience_years("Fresh graduate with strong skills") is None


def test_section_detection():
    text = (
        "Asha Rao\nSUMMARY\nI value education highly.\nTechnical Skills:\nPython\n"
        "Education & Qualifications\nProjects\n"
    )
    assert detect_sections(text) == ["summary", "skills", "education", "projects"]


def test_skill_catalogue_is_valid_and_large_enough():
    names = skill_names()  # loading raises ValueError on duplicates or conflicting aliases
    assert len(names) >= 300
    assert len(names) == len(set(names))


def test_skills_in_order_of_first_mention():
    text = "We need SQL first, then Python, and later SQL again with Docker."
    assert extract_skills_in_order(text) == ["sql", "python", "docker"]
    assert extract_skills(text) == ["docker", "python", "sql"]  # extract_skills stays alphabetical


def test_soft_skills_are_recognised():
    assert is_soft_skill("communication") and is_soft_skill("teamwork")
    assert not is_soft_skill("python") and not is_soft_skill("sql")