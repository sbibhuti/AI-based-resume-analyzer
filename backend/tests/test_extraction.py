import asyncio

from app.ai.client import extract_resume
from app.schemas import ResumeExtraction


def test_extraction_schema_accepts_sparse_resume() -> None:
    result = ResumeExtraction.model_validate({"name": "Ada Lovelace", "skills": [{"name": "Python"}]})
    assert result.name == "Ada Lovelace"
    assert result.skills[0].category == "technical"
    assert result.experience == []


def test_extraction_without_provider_key_is_explicitly_pending() -> None:
    result = asyncio.run(extract_resume("A resume with enough text for local processing."))
    assert result is None