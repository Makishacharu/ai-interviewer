from pydantic import AnyHttpUrl, BaseModel, ConfigDict, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr

    model_config = ConfigDict(from_attributes=True)


class CandidateProfileFields(BaseModel):
    phone_number: str | None = Field(default=None, max_length=32)
    location: str | None = Field(default=None, max_length=120)
    target_role: str | None = Field(default=None, max_length=120)
    years_experience: str | None = Field(default=None, max_length=40)
    education: str | None = Field(default=None, max_length=160)
    graduation_year: str | None = Field(default=None, max_length=4)
    linkedin_url: AnyHttpUrl | None = None
    github_url: AnyHttpUrl | None = None
    portfolio_url: AnyHttpUrl | None = None
    skills: str | None = Field(default=None, max_length=1000)
    professional_summary: str | None = Field(default=None, max_length=1500)

    @field_validator(
        "phone_number", "location", "target_role", "years_experience", "education",
        "graduation_year", "linkedin_url", "github_url", "portfolio_url", "skills",
        "professional_summary", mode="before",
    )
    @classmethod
    def strip_optional_values(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value


class CandidateProfileUpdate(CandidateProfileFields):
    pass


class CandidateProfileResponse(CandidateProfileFields):
    user_id: int

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class ResumeUpdate(BaseModel):
    parsed_data: dict


class ResumeResponse(BaseModel):
    id: int
    filename: str
    parsed_data: dict
    text: str


class InterviewCreate(BaseModel):
    resume_id: int | None = None
    role: str = Field(min_length=2, max_length=100)
    experience: str = Field(min_length=1, max_length=40)
    difficulty: str = Field(min_length=1, max_length=40)
    mode: str = Field(pattern="^(text|video|chat)$")
    duration_minutes: int = Field(default=30, ge=5, le=30)


class AnswerRequest(BaseModel):
    answer: str = Field(min_length=1, max_length=12000)


class InterviewResponse(BaseModel):
    id: int
    role: str
    experience: str
    difficulty: str
    mode: str
    duration_minutes: int
    status: str
    score: float | None
    created_at: str
    completed_at: str | None


class AnswerDimensions(BaseModel):
    technical_correctness: float = Field(ge=0, le=100)
    relevance: float = Field(ge=0, le=100)
    reasoning: float = Field(ge=0, le=100)
    structure: float = Field(ge=0, le=100)
    practical_examples: float = Field(ge=0, le=100)


class AnswerFeedback(BaseModel):
    score: float = Field(ge=0, le=100)
    dimensions: AnswerDimensions = Field(
        description="Rubric scores from 0 to 100 for answer practice only."
    )
    evidence: list[str]
    correct_points: list[str]
    missing_points: list[str]
    incorrect_points: list[str]
    improvement_tip: str
    stronger_answer: str
    provider: str
    evaluation_method: str = "heuristic"
    sources: list[str] = Field(default_factory=list)


class GeneratedInterviewQuestion(BaseModel):
    question: str = Field(min_length=8, max_length=400)


class InterviewStepResponse(BaseModel):
    status: str
    question: str | None = None
    question_number: int | None = None
    total_questions: int
    feedback: AnswerFeedback | None = None
