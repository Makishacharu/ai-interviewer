import sys
from pathlib import Path
ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from backend.app.db.database import engine, get_db, initialize_database
from backend.app.models import Answer, CandidateProfile, Interview, Resume, User
from backend.app.schemas import (
    AnswerFeedback,
    AnswerRequest,
    CandidateProfileResponse,
    CandidateProfileUpdate,
    InterviewCreate,
    InterviewResponse,
    InterviewStepResponse,
    LoginRequest,
    RegisterRequest,
    ResumeResponse,
    ResumeUpdate,
    TokenResponse,
    UserResponse,
)
from backend.app.services.interview_engine import (
    AIProviderError,
    evaluate_answer,
    followup_for_answer,
    generate_interview_question,
    questions_for,
    varied_questions_for,
)
from backend.app.services.report_pdf import build_report_pdf
from backend.app.services.resume_parser import extract_text, parse_resume
from backend.app.services.transcription import (
    InvalidAudio,
    TranscriptionModelUnavailable,
    transcribe_audio,
)


app = FastAPI(title="AI Interview Platform API", version="1.0.0")
MAX_INTERVIEW_QUESTIONS = 16
frontend_origins = list(
    dict.fromkeys(
        [
            settings.frontend_origin,
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    )
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=frontend_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
security = HTTPBearer(auto_error=False)
initialize_database(engine)
settings.upload_dir.mkdir(parents=True, exist_ok=True)

def current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(security)
    ],
    db: Session = Depends(get_db),
) -> User:
    user_id = decode_access_token(credentials.credentials) if credentials else None
    user = db.get(User, user_id) if user_id else None
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in to continue.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def owned_resume(db: Session, resume_id: int, user_id: int) -> Resume:
    resume = db.scalar(
        select(Resume).where(Resume.id == resume_id, Resume.user_id == user_id)
    )
    if resume is None:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return resume


def owned_interview(db: Session, interview_id: int, user_id: int) -> Interview:
    interview = db.scalar(
        select(Interview).where(
            Interview.id == interview_id, Interview.user_id == user_id
        )
    )
    if interview is None:
        raise HTTPException(status_code=404, detail="Interview not found.")
    return interview


def interview_resume_text(db: Session, interview: Interview) -> str:
    if interview.resume_id is None:
        return ""
    resume = db.get(Resume, interview.resume_id)
    return resume.text if resume else ""


def interview_questions(db: Session, interview: Interview) -> list[str]:
    if interview.questions_json is not None:
        questions = json.loads(interview.questions_json)
        if not isinstance(questions, list) or not all(
            isinstance(question, str) for question in questions
        ):
            raise HTTPException(status_code=500, detail="Stored interview questions are invalid.")
        return questions

    if interview.question_mode == "adaptive":
        return []

    resume_text = interview_resume_text(db, interview)

    if interview.status != "draft":
        return questions_for(interview.role, resume_text)

    previous = db.scalar(
        select(Interview)
        .where(
            Interview.user_id == interview.user_id,
            Interview.role == interview.role,
            Interview.id != interview.id,
            Interview.status != "draft",
        )
        .order_by(Interview.id.desc())
        .limit(1)
    )
    previous_questions = []
    if previous is not None:
        if previous.questions_json is not None:
            previous_questions = json.loads(previous.questions_json)
        else:
            previous_questions = list(
                db.scalars(
                    select(Answer.question)
                    .where(
                        Answer.interview_id == previous.id,
                        Answer.is_followup.is_(False),
                    )
                    .order_by(Answer.id)
                ).all()
            )

    return varied_questions_for(
        interview.role,
        resume_text,
        seed=f"{interview.user_id}:{interview.id}",
        avoid=previous_questions,
    )


def interview_response(interview: Interview) -> InterviewResponse:
    return InterviewResponse(
        id=interview.id,
        role=interview.role,
        experience=interview.experience,
        difficulty=interview.difficulty,
        mode=interview.mode,
        duration_minutes=interview.duration_minutes,
        status=interview.status,
        score=interview.score,
        created_at=interview.created_at.isoformat(),
        completed_at=interview.completed_at.isoformat() if interview.completed_at else None,
    )


def update_interview_score(interview: Interview) -> None:
    scored = [answer.score for answer in interview.answers if not answer.skipped]
    interview.score = round(sum(scored) / len(scored), 1) if scored else 0


def finish_interview(interview: Interview) -> None:
    update_interview_score(interview)
    interview.status = "completed"
    interview.completed_at = datetime.now(timezone.utc)


def make_report(db: Session, interview: Interview) -> dict:
    previous = db.scalars(
        select(Interview)
        .where(
            Interview.user_id == interview.user_id,
            Interview.status == "completed",
            Interview.id != interview.id,
        )
        .order_by(Interview.completed_at.desc())
    ).first()
    answer_rows = [
        {
            "question": row.question,
            "answer": row.answer_text,
            "score": row.score,
            "skipped": bool(row.skipped),
            "is_followup": row.is_followup,
            "feedback": json.loads(row.feedback),
        }
        for row in interview.answers
    ]
    dimension_scores: dict[str, list[float]] = {}
    for row in answer_rows:
        if row["skipped"]:
            continue
        for name, value in row["feedback"].get("dimensions", {}).items():
            dimension_scores.setdefault(name, []).append(value)
    resume = db.get(Resume, interview.resume_id) if interview.resume_id else None
    resume_data = json.loads(resume.parsed_data) if resume else {}
    resume_tips = (
        [
            "Add a concise professional summary that reflects only your verified experience.",
            "For each listed project, state your specific contribution and explain a verifiable outcome.",
            "Keep skills aligned with examples you can discuss during an interview.",
        ]
        if resume_data else
        ["Add a resume to a future practice session to receive resume-specific review."]
    )
    return {
        "id": interview.id,
        "role": interview.role,
        "difficulty": interview.difficulty,
        "mode": interview.mode,
        "score": interview.score or 0,
        "answers": answer_rows,
        "strengths": [f"You submitted {sum(not item['skipped'] for item in answer_rows)} answers for review."],
        "skill_scores": {
            name: round(sum(scores) / len(scores), 1)
            for name, scores in dimension_scores.items() if scores
        },
        "resume_tips": resume_tips,
        "improvements": [
            item["feedback"].get("improvement_tip", "")
            for item in answer_rows if item["feedback"].get("improvement_tip")
        ],
        "learning_plan": [
            "Review a core concept related to your target role.",
            "Practice explaining one project with your specific contribution.",
            "Solve one role-relevant problem and explain your approach.",
            "Review trade-offs and edge cases for a technical topic.",
            "Practice a concise answer using a concrete example.",
            "Revisit questions with the lowest practice score.",
            "Complete a short mock interview and reflect on progress.",
        ],
        "previous_score": previous.score if previous else None,
        "score_change": round((interview.score or 0) - previous.score, 1)
        if previous and previous.score is not None else None,
        "provider": next(
            (
                item["feedback"].get("provider")
                for item in answer_rows
                if item["feedback"].get("provider")
            ),
            "local-mock",
        ),
    }


@app.get("/api/health")
def health():
    return {"status": "ok", "ai_provider": settings.ai_provider}


@app.post("/api/v1/auth/register", response_model=TokenResponse, status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    normalized_email = payload.email.lower()
    if db.scalar(select(User).where(User.email == normalized_email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user = User(
        name=payload.name.strip(),
        email=normalized_email,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenResponse(
        access_token=create_access_token(user.id),
        user=UserResponse.model_validate(user),
    )


@app.post("/api/v1/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    return TokenResponse(
        access_token=create_access_token(user.id),
        user=UserResponse.model_validate(user),
    )


@app.get("/api/v1/auth/me", response_model=UserResponse)
def me(user: User = Depends(current_user)):
    return UserResponse.model_validate(user)


@app.get("/api/v1/profile", response_model=CandidateProfileResponse)
def get_candidate_profile(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    profile = db.get(CandidateProfile, user.id)
    if profile is None:
        return CandidateProfileResponse(user_id=user.id)
    return CandidateProfileResponse.model_validate(profile)


@app.put("/api/v1/profile", response_model=CandidateProfileResponse)
def update_candidate_profile(
    payload: CandidateProfileUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    profile = db.get(CandidateProfile, user.id)
    if profile is None:
        profile = CandidateProfile(user_id=user.id)
    for field, value in payload.model_dump(mode="json").items():
        setattr(profile, field, value)
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return CandidateProfileResponse.model_validate(profile)


@app.post("/api/v1/resumes", response_model=ResumeResponse, status_code=201)
async def upload_resume(
    file: UploadFile = File(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    filename = Path(file.filename or "").name
    suffix = Path(filename).suffix.lower()
    if suffix not in {".pdf", ".docx"}:
        raise HTTPException(status_code=415, detail="Upload a PDF or DOCX resume.")
    content = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail=f"Resume must be {settings.max_upload_mb} MB or smaller.",
        )
    try:
        text = extract_text(filename, content)
    except (ValueError, RuntimeError) as error:
        raise HTTPException(status_code=422, detail=f"Could not read resume: {error}") from error
    if not text:
        raise HTTPException(status_code=422, detail="No readable text was found in the resume.")
    resume = Resume(
        user_id=user.id,
        filename=filename[:255],
        content_type=file.content_type or "application/octet-stream",
        text=text,
        parsed_data=json.dumps(parse_resume(text)),
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return ResumeResponse(
        id=resume.id,
        filename=resume.filename,
        parsed_data=json.loads(resume.parsed_data),
        text=resume.text,
    )


@app.get("/api/v1/resumes/{resume_id}", response_model=ResumeResponse)
def get_resume(
    resume_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    resume = owned_resume(db, resume_id, user.id)
    return ResumeResponse(
        id=resume.id, filename=resume.filename,
        parsed_data=json.loads(resume.parsed_data), text=resume.text,
    )


@app.patch("/api/v1/resumes/{resume_id}", response_model=ResumeResponse)
def update_resume(
    resume_id: int,
    payload: ResumeUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    resume = owned_resume(db, resume_id, user.id)
    resume.parsed_data = json.dumps(payload.parsed_data)
    db.commit()
    return ResumeResponse(
        id=resume.id, filename=resume.filename,
        parsed_data=payload.parsed_data, text=resume.text,
    )


@app.get("/api/v1/roles")
def roles():
    return {
        "roles": [
            "AI/ML Engineer", "Python Developer", "Data Scientist",
            "Data Analyst", "Frontend Developer", "Backend Developer",
            "Full Stack Developer", "Software Developer",
        ],
        "experience_levels": ["Fresher", "0–1 Year", "1–3 Years", "3+ Years"],
        "difficulties": ["Beginner", "Intermediate", "Advanced"],
    }


@app.post("/api/v1/interviews", response_model=InterviewResponse, status_code=201)
def create_interview(
    payload: InterviewCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if payload.resume_id is not None:
        owned_resume(db, payload.resume_id, user.id)
    interview = Interview(
        user_id=user.id,
        resume_id=payload.resume_id,
        role=payload.role,
        experience=payload.experience,
        difficulty=payload.difficulty,
        mode=payload.mode,
        question_mode=(
            "adaptive" if settings.ai_provider.strip().lower() == "ollama" else "legacy"
        ),
        duration_minutes=payload.duration_minutes,
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)
    return interview_response(interview)


@app.get("/api/v1/interviews", response_model=list[InterviewResponse])
def list_interviews(user: User = Depends(current_user), db: Session = Depends(get_db)):
    items = db.scalars(
        select(Interview).where(Interview.user_id == user.id).order_by(Interview.created_at.desc())
    ).all()
    return [interview_response(item) for item in items]


@app.delete("/api/v1/interviews/{session_id}", status_code=204)
def delete_interview(
    session_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    interview = owned_interview(db, session_id, user.id)
    db.delete(interview)
    db.commit()
    return Response(status_code=204)


@app.delete("/api/v1/interviews", status_code=204)
def delete_interview_history(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    interviews = db.scalars(
        select(Interview).where(Interview.user_id == user.id)
    ).all()
    for interview in interviews:
        db.delete(interview)
    db.commit()
    return Response(status_code=204)


@app.get("/api/v1/interviews/{session_id}", response_model=dict)
def get_interview(
    session_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    interview = owned_interview(db, session_id, user.id)
    questions = interview_questions(db, interview)
    current_prompt = interview.pending_followup
    if current_prompt is None and interview.current_question < len(questions):
        current_prompt = questions[interview.current_question]
    return {
        **interview_response(interview).model_dump(),
        "current_question": interview.current_question,
        "current_prompt": current_prompt,
        "question_number": len(interview.answers) + 1,
        "total_questions": (
            MAX_INTERVIEW_QUESTIONS
            if interview.question_mode == "adaptive"
            else len(questions) * 2
        ),
        "answers": [
            {
                "question": answer.question,
                "answer": answer.answer_text,
                "score": answer.score,
                "feedback": json.loads(answer.feedback),
                "skipped": bool(answer.skipped),
                "is_followup": answer.is_followup,
            }
            for answer in interview.answers
        ],
        "questions": questions,
    }


@app.post("/api/v1/interviews/{session_id}/start", response_model=InterviewStepResponse)
def start_interview(
    session_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    interview = owned_interview(db, session_id, user.id)
    if interview.status != "draft":
        raise HTTPException(status_code=409, detail="This interview has already started.")
    if interview.question_mode == "adaptive":
        try:
            first_question = generate_interview_question(
                role=interview.role,
                experience=interview.experience,
                difficulty=interview.difficulty,
                resume_text=interview_resume_text(db, interview),
            )
        except AIProviderError as error:
            raise HTTPException(status_code=503, detail=str(error)) from error
        questions = [first_question]
    else:
        questions = interview_questions(db, interview)
    interview.status = "in_progress"
    interview.current_question = 0
    interview.pending_followup = None
    interview.questions_json = json.dumps(questions)
    db.commit()
    return InterviewStepResponse(
        status=interview.status,
        question=questions[0],
        question_number=1,
        total_questions=(
            MAX_INTERVIEW_QUESTIONS
            if interview.question_mode == "adaptive"
            else len(questions) * 2
        ),
    )


def advance_interview(
    db: Session,
    interview: Interview,
    answer_text: str,
    skipped: bool,
) -> InterviewStepResponse:
    questions = interview_questions(db, interview)
    index = interview.current_question
    if interview.status != "in_progress":
        raise HTTPException(status_code=409, detail="This interview is not in progress.")
    if index >= len(questions):
        raise HTTPException(status_code=409, detail="There are no questions remaining.")

    if interview.question_mode == "adaptive":
        prompt = questions[index]
        try:
            feedback = evaluate_answer(
                prompt,
                answer_text,
                role=interview.role,
                experience=interview.experience,
                difficulty=interview.difficulty,
            ) if not skipped else None
        except AIProviderError as error:
            raise HTTPException(status_code=503, detail=str(error)) from error

        answer = Answer(
            interview_id=interview.id,
            question=prompt,
            answer_text=answer_text,
            score=feedback.score if feedback else 0,
            feedback=feedback.model_dump_json() if feedback else "{}",
            skipped=int(skipped),
            is_followup=index > 0,
        )
        db.add(answer)
        db.flush()
        answered = db.scalars(
            select(Answer)
            .where(Answer.interview_id == interview.id)
            .order_by(Answer.id)
        ).all()
        if len(answered) >= MAX_INTERVIEW_QUESTIONS:
            finish_interview(interview)
            db.commit()
            return InterviewStepResponse(
                status=interview.status,
                total_questions=MAX_INTERVIEW_QUESTIONS,
                feedback=feedback,
            )

        history = [
            {"question": item.question, "answer": item.answer_text}
            for item in answered if not item.skipped
        ]
        try:
            next_question = generate_interview_question(
                role=interview.role,
                experience=interview.experience,
                difficulty=interview.difficulty,
                resume_text=interview_resume_text(db, interview),
                history=history,
                avoid_questions=questions,
            )
        except AIProviderError as error:
            raise HTTPException(status_code=503, detail=str(error)) from error

        questions.append(next_question)
        interview.questions_json = json.dumps(questions)
        interview.current_question = index + 1
        db.commit()
        return InterviewStepResponse(
            status=interview.status,
            question=next_question,
            question_number=len(answered) + 1,
            total_questions=MAX_INTERVIEW_QUESTIONS,
            feedback=feedback,
        )

    answering_followup = interview.pending_followup is not None
    prompt = interview.pending_followup if answering_followup else questions[index]
    try:
        feedback = evaluate_answer(
            prompt,
            answer_text,
            role=interview.role,
            experience=interview.experience,
            difficulty=interview.difficulty,
        ) if not skipped else None
    except AIProviderError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    answer = Answer(
        interview_id=interview.id,
        question=prompt,
        answer_text=answer_text,
        score=feedback.score if feedback else 0,
        feedback=feedback.model_dump_json() if feedback else "{}",
        skipped=int(skipped),
        is_followup=answering_followup,
    )
    db.add(answer)
    if answering_followup or skipped:
        interview.pending_followup = None
        interview.current_question += 1
    else:
        interview.pending_followup = followup_for_answer(
            answer_text, interview.current_question, interview.id
        )

    db.flush()
    if interview.current_question >= len(questions) and interview.pending_followup is None:
        finish_interview(interview)
        db.commit()
        return InterviewStepResponse(
            status=interview.status,
            total_questions=len(questions) * 2,
            feedback=feedback,
        )
    next_question = interview.pending_followup or questions[interview.current_question]
    question_number = len(interview.answers) + 1
    db.commit()
    return InterviewStepResponse(
        status=interview.status,
        question=next_question,
        question_number=question_number,
        total_questions=len(questions) * 2,
        feedback=feedback,
    )


@app.post("/api/v1/interviews/{session_id}/answers", response_model=InterviewStepResponse)
def submit_answer(
    session_id: int,
    payload: AnswerRequest,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    interview = owned_interview(db, session_id, user.id)
    return advance_interview(db, interview, payload.answer.strip(), False)


@app.post("/api/v1/interviews/{session_id}/skip", response_model=InterviewStepResponse)
def skip_question(
    session_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    interview = owned_interview(db, session_id, user.id)
    return advance_interview(db, interview, "", True)


@app.post("/api/v1/interviews/{session_id}/transcribe")
async def transcribe_interview_answer(
    session_id: int,
    file: UploadFile = File(...),
    partial: bool = False,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    interview = owned_interview(db, session_id, user.id)
    if interview.mode != "video" or interview.status != "in_progress":
        raise HTTPException(
            status_code=409,
            detail="Audio transcription is available only during an active video interview.",
        )
    if not (file.content_type or "").lower().startswith("audio/"):
        raise HTTPException(status_code=415, detail="Upload an audio recording.")
    audio = await file.read(20 * 1024 * 1024 + 1)
    if len(audio) > 20 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Audio recording must be 20 MB or smaller.")
    suffix = Path(file.filename or "").suffix.lower()
    try:
        transcript = await run_in_threadpool(transcribe_audio, audio, suffix)
    except TranscriptionModelUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except InvalidAudio as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    if not transcript:
        if partial:
            return {"transcript": "", "model": "whisper-base.en", "offline": True}
        raise HTTPException(
            status_code=422,
            detail="No speech was detected. Try again in a quieter place and speak clearly.",
        )
    return {"transcript": transcript, "model": "whisper-base.en", "offline": True}


@app.post("/api/v1/interviews/{session_id}/end", response_model=InterviewResponse)
def end_interview(
    session_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    interview = owned_interview(db, session_id, user.id)
    if interview.status == "draft":
        raise HTTPException(status_code=409, detail="Start the interview before ending it.")
    if interview.status != "completed":
        finish_interview(interview)
        db.commit()
        db.refresh(interview)
    return interview_response(interview)


@app.get("/api/v1/interviews/{session_id}/report")
def get_report(
    session_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    interview = owned_interview(db, session_id, user.id)
    if interview.status != "completed":
        raise HTTPException(status_code=409, detail="Complete the interview to view its report.")
    return make_report(db, interview)


@app.get("/api/v1/reports/{report_id}/pdf")
def download_report(
    report_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    interview = owned_interview(db, report_id, user.id)
    if interview.status != "completed":
        raise HTTPException(status_code=409, detail="Complete the interview before exporting a report.")
    pdf_bytes = build_report_pdf(make_report(db, interview))
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="interview-report-{report_id}.pdf"'},
    )
