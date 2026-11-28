from app.services.scoring import calculate_score
from app.services.skill_matcher import match_skills


def test_aliases_and_score_are_deterministic() -> None:
    matches = match_skills("ReactJS and Postgres experience with 4 years experience", [("React", "high"), ("PostgreSQL", "high"), ("Docker", "high")])
    assert [item.status for item in matches] == ["strong", "strong", "missing"]
    result = calculate_score(matches, "ReactJS and Postgres experience with 4 years experience", "React PostgreSQL Docker engineer")
    assert result.skills == 67
    assert 0 <= result.overall <= 100


def test_related_ecosystem_is_semantic_match() -> None:
    matches = match_skills("Built several React applications", [("Next.js", "high")])
    assert matches[0].status == "semantic"
    assert matches[0].score == 70