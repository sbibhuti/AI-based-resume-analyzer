import json
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.ai.prompts.job_extraction import SYSTEM_PROMPT as JOB_SYSTEM_PROMPT, user_prompt as job_user_prompt
from app.ai.prompts.resume_extraction import SYSTEM_PROMPT, user_prompt
from app.ai.prompts.interview_generation import SYSTEM_PROMPT as INTERVIEW_SYSTEM_PROMPT, user_prompt as interview_user_prompt
from app.ai.prompts.interview_evaluation import SYSTEM_PROMPT as EVALUATION_SYSTEM_PROMPT, user_prompt as evaluation_user_prompt
from app.config import settings
from app.schemas import JobExtraction, ResumeExtraction
from app.schemas import InterviewEvaluation, InterviewSet


class LLMExtractionError(RuntimeError):
    pass


ModelT = TypeVar("ModelT", bound=BaseModel)


def provider_configured() -> bool:
    return bool(settings.openai_api_key)


def _endpoint(path: str) -> str:
    return f"{settings.openai_base_url.rstrip('/')}/{path.lstrip('/')}"


async def _structured_completion(body: dict[str, Any], model_type: type[ModelT]) -> ModelT:
    if not settings.openai_api_key:
        raise LLMExtractionError("An LLM provider is not configured.")
    headers = {"Authorization": f"Bearer {settings.openai_api_key}", "Content-Type": "application/json"}
    last_error: Exception | None = None
    for _ in range(2):
        try:
            async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
                response = await client.post(_endpoint("chat/completions"), headers=headers, json=body)
                response.raise_for_status()
                content = response.json()["choices"][0]["message"].get("content")
                if not isinstance(content, str):
                    raise LLMExtractionError("The model returned no structured content.")
                return model_type.model_validate(json.loads(content))
        except (httpx.HTTPError, KeyError, IndexError, TypeError, json.JSONDecodeError, ValidationError, LLMExtractionError) as exc:
            last_error = exc
    raise LLMExtractionError("Structured generation failed after a controlled retry.") from last_error


async def extract_resume(resume_text: str) -> ResumeExtraction | None:
    if not settings.openai_api_key:
        return None
    schema = ResumeExtraction.model_json_schema()
    request_body: dict[str, Any] = {
        "model": settings.llm_model,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt(resume_text)},
        ],
        "response_format": {"type": "json_schema", "json_schema": {"name": "resume_extraction", "strict": True, "schema": schema}},
    }
    return await _structured_completion(request_body, ResumeExtraction)


async def extract_job(description: str) -> JobExtraction | None:
    if not settings.openai_api_key:
        return None

    schema = JobExtraction.model_json_schema()
    request_body = {"model": settings.llm_model, "temperature": 0, "messages": [{"role": "system", "content": JOB_SYSTEM_PROMPT}, {"role": "user", "content": job_user_prompt(description)}], "response_format": {"type": "json_schema", "json_schema": {"name": "job_extraction", "strict": True, "schema": schema}}}
    return await _structured_completion(request_body, JobExtraction)


async def generate_interview(resume_context: str, job_description: str, gaps: str, count: int = 10) -> InterviewSet:
    if not settings.openai_api_key:
        raise LLMExtractionError("An LLM provider is required to generate interview questions.")
    schema = InterviewSet.model_json_schema()
    body = {"model": settings.llm_model, "temperature": 0.2, "messages": [{"role": "system", "content": INTERVIEW_SYSTEM_PROMPT}, {"role": "user", "content": interview_user_prompt(resume_context, job_description, gaps, count)}], "response_format": {"type": "json_schema", "json_schema": {"name": "interview_set", "strict": True, "schema": schema}}}
    return await _structured_completion(body, InterviewSet)


async def evaluate_interview(question: str, answer: str, expected_answer: str) -> InterviewEvaluation:
    if not settings.openai_api_key:
        raise LLMExtractionError("An LLM provider is required to evaluate interview answers.")
    body = {"model": settings.llm_model, "temperature": 0, "messages": [{"role": "system", "content": EVALUATION_SYSTEM_PROMPT}, {"role": "user", "content": evaluation_user_prompt(question, answer, expected_answer)}], "response_format": {"type": "json_schema", "json_schema": {"name": "interview_evaluation", "strict": True, "schema": InterviewEvaluation.model_json_schema()}}}
    return await _structured_completion(body, InterviewEvaluation)