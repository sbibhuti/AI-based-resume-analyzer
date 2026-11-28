from uuid import uuid4

from app.schemas import AnalysisResult, JobCreate, ResumeSummary
from app.services.scoring import calculate_score
from app.services.skill_matcher import match_skills

resumes: dict[str, tuple[ResumeSummary, str]] = {}
jobs: dict[str, JobCreate] = {}
analyses: dict[str, AnalysisResult] = {}


def create_analysis(resume_id: str, job_id: str) -> AnalysisResult:
    resume, resume_text = resumes[resume_id]
    job = jobs[job_id]
    requirements = [(skill, "high") for skill in ["React", "TypeScript", "Next.js", "PostgreSQL", "Docker", "AWS"] if skill.lower() in job.description.lower()]
    matches = match_skills(resume_text, requirements)
    scores = calculate_score(matches, resume_text, job.description)
    result = AnalysisResult(
        id=str(uuid4()), overall_score=scores.overall, skills_score=scores.skills,
        experience_score=scores.experience, keyword_score=scores.keywords, education_score=scores.education,
        strong_matches=[{"name": m.name, "status": m.status, "importance": "high", "evidence": m.evidence, "score": m.score} for m in matches if m.status == "strong"],
        partial_matches=[{"name": m.name, "status": m.status, "importance": "high", "evidence": m.evidence, "score": m.score} for m in matches if m.status == "partial"],
        missing_skills=[{"name": m.name, "status": m.status, "importance": "high", "evidence": m.evidence, "score": m.score} for m in matches if m.status == "missing"],
        strengths=["Clear technical experience" if scores.experience >= 70 else "Transferable experience identified", "Resume structure is readable"],
        roadmap=[{"skill": m.name, "priority": "High", "estimated_time": "5 days", "reason": "Required by the target role", "status": "Not started"} for m in matches if m.status != "strong"],
    )
    analyses[result.id] = result
    return result