from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    email: str
    name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: str
    email: str
    name: str


class ResumeSkill(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(default="technical", max_length=60)
    proficiency: str | None = Field(default=None, max_length=40)
    years_of_experience: float | None = Field(default=None, ge=0, le=80)


class WorkExperience(BaseModel):
    company: str = Field(min_length=1, max_length=160)
    title: str = Field(min_length=1, max_length=160)
    start_date: str | None = Field(default=None, max_length=40)
    end_date: str | None = Field(default=None, max_length=40)
    responsibilities: list[str] = Field(default_factory=list, max_length=30)
    technologies: list[str] = Field(default_factory=list, max_length=50)


class Education(BaseModel):
    institution: str = Field(min_length=1, max_length=200)
    degree: str | None = Field(default=None, max_length=160)
    field_of_study: str | None = Field(default=None, max_length=160)
    graduation_date: str | None = Field(default=None, max_length=40)


class Project(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    technologies: list[str] = Field(default_factory=list, max_length=50)


class ResumeExtraction(BaseModel):
    name: str | None = Field(default=None, max_length=160)
    email: str | None = Field(default=None, max_length=320)
    phone: str | None = Field(default=None, max_length=60)
    location: str | None = Field(default=None, max_length=160)
    summary: str | None = Field(default=None, max_length=3000)
    skills: list[ResumeSkill] = Field(default_factory=list, max_length=200)
    experience: list[WorkExperience] = Field(default_factory=list, max_length=50)
    education: list[Education] = Field(default_factory=list, max_length=30)
    certifications: list[str] = Field(default_factory=list, max_length=50)
    projects: list[Project] = Field(default_factory=list, max_length=50)
    achievements: list[str] = Field(default_factory=list, max_length=50)


class JobSkill(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(default="technical", max_length=60)
    classification: str = Field(default="required", pattern="^(required|preferred|nice_to_have)$")
    importance: str = Field(default="medium", pattern="^(critical|high|medium|low)$")


class JobExtraction(BaseModel):
    title: str | None = Field(default=None, max_length=160)
    years_of_experience: float | None = Field(default=None, ge=0, le=80)
    required_skills: list[JobSkill] = Field(default_factory=list, max_length=200)
    programming_languages: list[str] = Field(default_factory=list, max_length=50)
    frameworks: list[str] = Field(default_factory=list, max_length=50)
    databases: list[str] = Field(default_factory=list, max_length=50)
    cloud_technologies: list[str] = Field(default_factory=list, max_length=50)
    devops_technologies: list[str] = Field(default_factory=list, max_length=50)
    soft_skills: list[str] = Field(default_factory=list, max_length=50)
    education_requirements: list[str] = Field(default_factory=list, max_length=30)
    certifications: list[str] = Field(default_factory=list, max_length=30)
    responsibilities: list[str] = Field(default_factory=list, max_length=50)
    important_keywords: list[str] = Field(default_factory=list, max_length=100)


class JobCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    company: str = Field(default="Target company", max_length=160)
    description: str = Field(min_length=40)


class ResumeSummary(BaseModel):
    id: str
    file_name: str
    file_type: str
    extracted_text_length: int
    extraction_status: str = "pending"


class AnalysisCreate(BaseModel):
    resume_id: str
    job_id: str


class AnalysisJobResponse(BaseModel):
    id: str
    status: str
    analysis_id: str | None = None
    error: str | None = None


class SkillResult(BaseModel):
    name: str
    status: str
    importance: str
    evidence: str
    score: int


class AnalysisResult(BaseModel):
    id: str
    overall_score: int
    skills_score: int
    experience_score: int
    keyword_score: int
    education_score: int
    strong_matches: list[SkillResult]
    partial_matches: list[SkillResult]
    missing_skills: list[SkillResult]
    strengths: list[str]
    roadmap: list[dict[str, str]]


class InterviewQuestionData(BaseModel):
    question: str = Field(min_length=10, max_length=1000)
    category: str = Field(max_length=60)
    difficulty: str = Field(pattern="^(Easy|Medium|Hard)$")
    related_skill: str = Field(max_length=120)
    why_this_question: str = Field(max_length=1000)
    expected_answer: str = Field(max_length=3000)
    key_points: list[str] = Field(max_length=20)
    common_mistakes: list[str] = Field(max_length=20)


class InterviewSet(BaseModel):
    questions: list[InterviewQuestionData] = Field(min_length=1, max_length=20)


class InterviewQuestionResponse(InterviewQuestionData):
    id: str


class InterviewAnswerRequest(BaseModel):
    answer: str = Field(min_length=10, max_length=10000)


class InterviewEvaluation(BaseModel):
    score: int = Field(ge=0, le=100)
    technical_accuracy: int = Field(ge=0, le=100)
    completeness: int = Field(ge=0, le=100)
    clarity: int = Field(ge=0, le=100)
    practical_reasoning: int = Field(ge=0, le=100)
    strengths: list[str] = Field(max_length=20)
    weaknesses: list[str] = Field(max_length=20)
    missing_points: list[str] = Field(max_length=20)
    feedback: str = Field(max_length=3000)
    ideal_answer: str = Field(max_length=5000)


class RoadmapUpdate(BaseModel):
    status: str = Field(pattern="^(Not started|In progress|Completed)$")


class RoadmapItemResponse(BaseModel):
    id: str
    analysis_id: str
    skill: str
    priority: str
    estimated_time: str
    reason: str
    resources: list[str]
    status: str


class AnalysisHistoryItem(BaseModel):
    id: str
    resume_file_name: str
    job_title: str
    company: str
    overall_score: int
    created_at: str