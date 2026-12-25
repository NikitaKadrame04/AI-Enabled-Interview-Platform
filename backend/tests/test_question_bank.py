import pytest

from app.models import INTERVIEW_TYPES
from app.services import question_bank
from app.services.question_bank import DIFFICULTIES, pick_questions
from app.services.skill_extractor import skill_names


def texts(questions):
    return [q["text"] for q in questions]


def test_bank_is_valid_and_big_enough():
    data = question_bank._load()  # raises ValueError for a bad or duplicated question
    for interview_type in question_bank.BANK_TYPES:
        pool = data["types"][interview_type]
        assert len(pool) >= 10
        assert {difficulty for difficulty, _ in pool} == set(DIFFICULTIES)  # every level is covered
    assert len(data["skills"]) >= 20
    for entries in data["skills"].values():
        assert [difficulty for difficulty, _ in entries] == list(DIFFICULTIES)


def test_every_bank_skill_is_a_known_skill():
    assert set(question_bank.bank_skills()) <= set(skill_names())


def test_every_interview_type_can_be_picked():
    for interview_type in INTERVIEW_TYPES:
        questions = pick_questions(interview_type, 5, seed=1)
        assert len(questions) == 5
        assert len(set(texts(questions))) == 5
        for question in questions:
            assert question["source"] == "bank"
            assert question["difficulty"] in DIFFICULTIES
            if interview_type != "mixed":
                assert question["type"] == interview_type


def test_excluded_questions_are_never_returned():
    first = pick_questions("hr", 6, seed=3)
    second = pick_questions("hr", 6, seed=3, exclude=texts(first) + ["  WHY should we HIRE you over other candidates? "])
    assert not set(texts(first)) & set(texts(second))
    assert "Why should we hire you over other candidates?" not in texts(second)


def test_asking_for_more_than_exists_returns_everything_once():
    questions = pick_questions("hr", 100, seed=1)
    assert len(questions) == 12
    assert len(set(texts(questions))) == 12


def test_technical_questions_come_from_the_given_skills_in_turn():
    questions = pick_questions("technical", 4, skills=["python", "sql"], difficulty="medium", seed=1)
    assert [q["skill"] for q in questions] == ["python", "sql", "python", "sql"]
    assert questions[0]["difficulty"] == "medium"
    assert questions[1]["difficulty"] == "medium"


def test_technical_falls_back_to_general_questions():
    questions = pick_questions("technical", 5, skills=["python"], seed=1)
    assert [q["skill"] for q in questions[:3]] == ["python"] * 3  # all three python questions
    assert all(q["skill"] is None for q in questions[3:])
    assert pick_questions("technical", 2, skills=["not-a-skill"], seed=1)[0]["skill"] is None
    assert pick_questions("technical", 1, skills=["Python"], seed=1)[0]["skill"] == "python"  # case ignored


def test_difficulty_prefers_the_closest_level():
    hard = pick_questions("hr", 3, difficulty="hard", seed=1)
    assert {q["difficulty"] for q in hard} == {"hard"}
    easy = pick_questions("situational", 2, difficulty="easy", seed=1)
    assert {q["difficulty"] for q in easy} == {"easy"}
    many_hard = pick_questions("hr", 6, difficulty="hard", seed=1)  # only 3 hard exist, so medium comes next
    assert [q["difficulty"] for q in many_hard] == ["hard"] * 3 + ["medium"] * 3


def test_mixed_takes_turns_between_all_types():
    questions = pick_questions("mixed", 8, skills=["react"], seed=1)
    assert [q["type"] for q in questions] == ["technical", "hr", "behavioral", "situational"] * 2
    assert questions[0]["skill"] == "react"


def test_same_seed_gives_the_same_questions_and_other_seeds_differ():
    assert pick_questions("behavioral", 5, seed=7) == pick_questions("behavioral", 5, seed=7)
    assert any(
        texts(pick_questions("behavioral", 5, seed=7)) != texts(pick_questions("behavioral", 5, seed=other))
        for other in range(8, 14)
    )


def test_bad_arguments_are_rejected():
    with pytest.raises(ValueError):
        pick_questions("cooking", 3)
    with pytest.raises(ValueError):
        pick_questions("hr", 0)
    with pytest.raises(ValueError):
        pick_questions("hr", 3, difficulty="impossible")