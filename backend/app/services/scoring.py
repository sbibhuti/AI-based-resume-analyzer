from dataclasses import dataclass

from app.services.skill_matcher import SkillMatch, score_matches


@dataclass(frozen=True)
class ScoreBreakdown:
    overall: int
    skills: int
    experience: int
    keywords: int
    education: int


def calculate_score(matches: list[SkillMatch], resume_text: str, job_text: str) -> ScoreBreakdown:
    skills = score_matches(matches)
    experience = 80 if any(word in resume_text.lower() for word in ("years", "experience", "engineer")) else 45
    keyword_hits = sum(1 for word in set(job_text.lower().split()) if len(word) > 5 and word in resume_text.lower())
    keyword_total = max(1, len({word for word in job_text.lower().split() if len(word) > 5}))
    keywords = min(100, round(keyword_hits / keyword_total * 100))
    education = 85 if any(word in resume_text.lower() for word in ("bachelor", "master", "degree", "university")) else 50
    overall = round(skills * 0.45 + experience * 0.25 + keywords * 0.15 + education * 0.15)
    return ScoreBreakdown(overall, skills, experience, keywords, education)