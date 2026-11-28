from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.client import LLMExtractionError, evaluate_interview, generate_interview
from app.db.models import Analysis, InterviewEvaluation, InterviewQuestion, JobDescription, Resume
from app.db.session import get_session
from app.dependencies import CurrentUser
from app.schemas import InterviewAnswerRequest, InterviewEvaluation as EvaluationSchema, InterviewQuestionResponse

router = APIRouter()


@router.post("/generate", response_model=list[InterviewQuestionResponse], status_code=201)
async def generate_questions(analysis_id: str, current_user: CurrentUser, session: AsyncSession = Depends(get_session)) -> list[InterviewQuestionResponse]:
    analysis = await session.get(Analysis, analysis_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    resume = await session.get(Resume, analysis.resume_id)
    job = await session.get(JobDescription, analysis.job_description_id)
    if not resume or not job or resume.user_id != current_user.id or job.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    existing = (await session.scalars(select(InterviewQuestion).where(InterviewQuestion.analysis_id == analysis_id).order_by(InterviewQuestion.created_at))).all()
    if existing:
        return [InterviewQuestionResponse(id=item.id, question=item.question, category=item.category, difficulty=item.difficulty, related_skill=item.related_skill, why_this_question=item.why_this_question, expected_answer=item.expected_answer, key_points=item.key_points, common_mistakes=item.common_mistakes) for item in existing]
    try:
        context = "\n\n".join(analysis.analysis_json.get("retrieved_context", [])) or resume.raw_text[:18000]
        generated = await generate_interview(context, job.description, str(analysis.analysis_json.get("missing_skills", [])))
    except LLMExtractionError as exc:
        raise HTTPException(status_code=503, detail="Interview generation is unavailable until an LLM provider is configured.") from exc
    records = [InterviewQuestion(analysis_id=analysis.id, **item.model_dump()) for item in generated.questions]
    session.add_all(records)
    await session.commit()
    return [InterviewQuestionResponse(id=item.id, **item.model_dump()) for item in records]


@router.get("/{analysis_id}", response_model=list[InterviewQuestionResponse])
async def list_questions(analysis_id: str, current_user: CurrentUser, session: AsyncSession = Depends(get_session)) -> list[InterviewQuestionResponse]:
    analysis = await session.get(Analysis, analysis_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    resume = await session.get(Resume, analysis.resume_id)
    if not resume or resume.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    records = (await session.scalars(select(InterviewQuestion).where(InterviewQuestion.analysis_id == analysis_id).order_by(InterviewQuestion.created_at))).all()
    return [InterviewQuestionResponse(id=item.id, question=item.question, category=item.category, difficulty=item.difficulty, related_skill=item.related_skill, why_this_question=item.why_this_question, expected_answer=item.expected_answer, key_points=item.key_points, common_mistakes=item.common_mistakes) for item in records]


@router.get("/{question_id}/evaluations", response_model=list[EvaluationSchema])
async def list_evaluations(question_id: str, current_user: CurrentUser, session: AsyncSession = Depends(get_session)) -> list[EvaluationSchema]:
    question = await session.get(InterviewQuestion, question_id)
    analysis = await session.get(Analysis, question.analysis_id) if question else None
    resume = await session.get(Resume, analysis.resume_id) if analysis else None
    if not question or not resume or resume.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Interview question not found.")
    records = (await session.scalars(select(InterviewEvaluation).where(InterviewEvaluation.question_id == question_id).order_by(InterviewEvaluation.created_at.desc()))).all()
    return [EvaluationSchema.model_validate(record.evaluation_json) for record in records]


@router.post("/{question_id}/answer", response_model=EvaluationSchema, status_code=201)
async def answer_question(question_id: str, payload: InterviewAnswerRequest, current_user: CurrentUser, session: AsyncSession = Depends(get_session)) -> EvaluationSchema:
    question = await session.get(InterviewQuestion, question_id)
    analysis = await session.get(Analysis, question.analysis_id) if question else None
    resume = await session.get(Resume, analysis.resume_id) if analysis else None
    if not question or not resume or resume.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Interview question not found.")
    try:
        evaluation = await evaluate_interview(question.question, payload.answer, question.expected_answer)
    except LLMExtractionError as exc:
        raise HTTPException(status_code=503, detail="Answer evaluation is unavailable until an LLM provider is configured.") from exc
    record = InterviewEvaluation(question_id=question.id, answer=payload.answer, evaluation_json=evaluation.model_dump())
    session.add(record)
    await session.commit()
    return evaluation