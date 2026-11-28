import re
from dataclasses import dataclass

ALIASES = {
    "react.js": "react",
    "reactjs": "react",
    "next.js": "next.js",
    "postgres": "postgresql",
    "postgres sql": "postgresql",
    "node.js": "node",
    "nodejs": "node",
    "amazon web services": "aws",
}
RELATED_SKILLS = {
    "next.js": {"react"},
    "react": {"next.js", "frontend", "javascript"},
    "postgresql": {"sql", "database"},
    "aws": {"cloud", "devops"},
    "docker": {"containers", "devops"},
    "typescript": {"javascript"},
}


@dataclass(frozen=True)
class SkillMatch:
    name: str
    status: str
    score: int
    evidence: str


def normalize(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9+#. ]", " ", value.lower())
    cleaned = " ".join(cleaned.split())
    for alias, canonical in sorted(ALIASES.items(), key=lambda item: len(item[0]), reverse=True):
        cleaned = re.sub(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", canonical, cleaned)
    return cleaned


def match_skills(resume_text: str, requirements: list[tuple[str, str]]) -> list[SkillMatch]:
    text = normalize(resume_text)
    results: list[SkillMatch] = []
    for name, importance in requirements:
        canonical = normalize(name)
        if re.search(rf"(?<![a-z0-9]){re.escape(canonical)}(?![a-z0-9])", text):
            results.append(SkillMatch(name, "strong", 100, f"Explicitly found in resume text: {name}."))
        elif any(re.search(rf"(?<![a-z0-9]){re.escape(related)}(?![a-z0-9])", text) for related in RELATED_SKILLS.get(canonical, set())):
            results.append(SkillMatch(name, "semantic", 70, f"Related ecosystem evidence found for {name}."))
        elif any(token in text for token in canonical.split() if len(token) > 3):
            results.append(SkillMatch(name, "partial", 55, f"Related evidence found for {name}; depth is unclear."))
        else:
            results.append(SkillMatch(name, "missing", 0, f"No meaningful evidence found for {name}."))
    return results


def score_matches(matches: list[SkillMatch]) -> int:
    if not matches:
        return 0
    return round(sum(item.score for item in matches) / len(matches))