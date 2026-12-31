from io import BytesIO

from docx import Document
from sqlalchemy import create_engine, inspect, text

from backend.app.core.config import settings
from backend.app.db.database import initialize_database


def test_registration_login_and_me(client):
    payload = {"name": "Alex Morgan", "email": "alex@example.com", "password": "secure-pass-123"}
    registered = client.post("/api/v1/auth/register", json=payload)
    assert registered.status_code == 201
    assert registered.json()["user"]["email"] == payload["email"]
    assert "password" not in registered.json()["user"]

    login = client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert login.status_code == 200
    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert me.json()["name"] == payload["name"]


def test_candidate_profile_is_saved_only_for_its_account(client, auth_headers):
    initial = client.get("/api/v1/profile", headers=auth_headers)
    assert initial.status_code == 200
    assert initial.json()["phone_number"] is None

    details = {
        "phone_number": "+1 555 0100",
        "location": "Seattle, US",
        "target_role": "Python Developer",
        "years_experience": "2 years",
        "education": "BSc Computer Science",
        "graduation_year": "2024",
        "linkedin_url": "https://linkedin.com/in/alex",
        "github_url": "https://github.com/alex",
        "portfolio_url": "",
        "skills": "Python, SQL",
        "professional_summary": "Backend developer building reliable APIs.",
    }
    saved = client.put("/api/v1/profile", headers=auth_headers, json=details)
    assert saved.status_code == 200
    assert saved.json()["target_role"] == details["target_role"]
    assert saved.json()["linkedin_url"] == details["linkedin_url"]
    assert saved.json()["portfolio_url"] is None
    assert client.get("/api/v1/profile", headers=auth_headers).json()["skills"] == details["skills"]

    another_user = client.post(
        "/api/v1/auth/register",
        json={"name": "Taylor Reed", "email": "taylor@example.com", "password": "secure-pass-456"},
    ).json()
    other_profile = client.get(
        "/api/v1/profile",
        headers={"Authorization": f"Bearer {another_user['access_token']}"},
    )
    assert other_profile.status_code == 200
    assert other_profile.json()["target_role"] is None


def test_interview_duration_is_saved_and_capped_at_30_minutes(client, auth_headers):
    payload = {
        "role": "Python Developer",
        "experience": "Fresher",
        "difficulty": "Beginner",
        "mode": "text",
        "duration_minutes": 15,
    }
    created = client.post("/api/v1/interviews", headers=auth_headers, json=payload)
    assert created.status_code == 201
    assert created.json()["duration_minutes"] == 15

    payload["duration_minutes"] = 31
    too_long = client.post("/api/v1/interviews", headers=auth_headers, json=payload)
    assert too_long.status_code == 422


def test_existing_interview_tables_get_new_interview_columns():
    test_engine = create_engine("sqlite://")
    try:
        with test_engine.begin() as connection:
            connection.execute(text("CREATE TABLE interviews (id INTEGER PRIMARY KEY)"))
            connection.execute(text("CREATE TABLE answers (id INTEGER PRIMARY KEY)"))
        initialize_database(test_engine)
        interview_columns = {
            column["name"] for column in inspect(test_engine).get_columns("interviews")
        }
        answer_columns = {
            column["name"] for column in inspect(test_engine).get_columns("answers")
        }
        assert {
            "duration_minutes", "question_mode", "pending_followup", "questions_json"
        } <= interview_columns
        assert "is_followup" in answer_columns
    finally:
        test_engine.dispose()


def test_interview_requires_mode_then_completes_and_exports_report(client, auth_headers):
    missing_mode = client.post(
        "/api/v1/interviews",
        headers=auth_headers,
        json={"role": "Python Developer", "experience": "Fresher", "difficulty": "Beginner"},
    )
    assert missing_mode.status_code == 422

    created = client.post(
        "/api/v1/interviews",
        headers=auth_headers,
        json={
            "role": "Python Developer",
            "experience": "Fresher",
            "difficulty": "Beginner",
            "mode": "text",
        },
    )
    assert created.status_code == 201
    session_id = created.json()["id"]
    assert created.json()["status"] == "draft"

    started = client.post(f"/api/v1/interviews/{session_id}/start", headers=auth_headers)
    assert started.status_code == 200
    assert started.json()["question"]
    assert started.json()["question_number"] == 1

    for index in range(started.json()["total_questions"]):
        response = client.post(
            f"/api/v1/interviews/{session_id}/answers",
            headers=auth_headers,
            json={"answer": f"I worked through the problem because I tested an example carefully. Step {index}."},
        )
        assert response.status_code == 200

    assert response.json()["status"] == "completed"
    assert response.json()["feedback"]["evaluation_method"] == "heuristic"
    report = client.get(f"/api/v1/interviews/{session_id}/report", headers=auth_headers)
    assert report.status_code == 200
    assert len(report.json()["answers"]) == started.json()["total_questions"]
    assert report.json()["provider"] == "local-mock"
    assert report.json()["answers"][0]["feedback"]["evaluation_method"] == "heuristic"
    pdf = client.get(f"/api/v1/reports/{session_id}/pdf", headers=auth_headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")


def test_video_interview_starts_with_a_question_after_mode_is_selected(client, auth_headers):
    created = client.post(
        "/api/v1/interviews",
        headers=auth_headers,
        json={
            "role": "Data Analyst",
            "experience": "Fresher",
            "difficulty": "Beginner",
            "mode": "video",
        },
    )
    assert created.status_code == 201
    questions = client.get(
        f"/api/v1/interviews/{created.json()['id']}",
        headers=auth_headers,
    ).json()["questions"]
    started = client.post(
        f"/api/v1/interviews/{created.json()['id']}/start",
        headers=auth_headers,
    )
    assert started.status_code == 200
    assert started.json()["question_number"] == 1
    assert started.json()["question"] == questions[0]
    assert started.json()["status"] == "in_progress"


def test_answer_triggers_a_varied_followup_and_resume_keeps_it(client, auth_headers):
    created = client.post(
        "/api/v1/interviews",
        headers=auth_headers,
        json={
            "role": "Python Developer",
            "experience": "Fresher",
            "difficulty": "Beginner",
            "mode": "text",
        },
    ).json()
    session_id = created["id"]
    started = client.post(f"/api/v1/interviews/{session_id}/start", headers=auth_headers)
    assert started.json()["total_questions"] == 16
    question_set = client.get(
        f"/api/v1/interviews/{session_id}", headers=auth_headers
    ).json()["questions"]
    assert len(question_set) == 8
    assert len(set(question_set)) == 8

    first_answer = "I led a service migration that cut latency by 30 percent."
    first_followup = client.post(
        f"/api/v1/interviews/{session_id}/answers",
        headers=auth_headers,
        json={"answer": first_answer},
    ).json()
    assert first_answer.rstrip(".") in first_followup["question"]
    assert first_followup["question_number"] == 2

    next_main = client.post(
        f"/api/v1/interviews/{session_id}/answers",
        headers=auth_headers,
        json={"answer": "I used tracing to find a slow database query."},
    ).json()
    assert next_main["question"] == question_set[1]

    second_answer = "I designed a caching layer and verified it with load tests."
    second_followup = client.post(
        f"/api/v1/interviews/{session_id}/answers",
        headers=auth_headers,
        json={"answer": second_answer},
    ).json()
    assert second_answer.rstrip(".") in second_followup["question"]
    assert second_followup["question"] != first_followup["question"]
    assert second_followup["question_number"] == 4

    resumed = client.get(f"/api/v1/interviews/{session_id}", headers=auth_headers)
    assert resumed.json()["current_prompt"] == second_followup["question"]
    assert resumed.json()["question_number"] == 4

    client.post(f"/api/v1/interviews/{session_id}/end", headers=auth_headers)
    report = client.get(f"/api/v1/interviews/{session_id}/report", headers=auth_headers)
    assert [item["is_followup"] for item in report.json()["answers"]] == [False, True, False]


def test_same_candidate_gets_a_different_question_set_next_session(client, auth_headers):
    payload = {
        "role": "Python Developer",
        "experience": "Fresher",
        "difficulty": "Beginner",
        "mode": "text",
    }
    first = client.post("/api/v1/interviews", headers=auth_headers, json=payload).json()
    client.post(f"/api/v1/interviews/{first['id']}/start", headers=auth_headers)
    first_questions = client.get(
        f"/api/v1/interviews/{first['id']}", headers=auth_headers
    ).json()["questions"]

    second = client.post("/api/v1/interviews", headers=auth_headers, json=payload).json()
    client.post(f"/api/v1/interviews/{second['id']}/start", headers=auth_headers)
    second_questions = client.get(
        f"/api/v1/interviews/{second['id']}", headers=auth_headers
    ).json()["questions"]

    assert set(first_questions).isdisjoint(second_questions)


def test_adaptive_interview_uses_each_answer_to_generate_the_next_question(
    client, auth_headers, monkeypatch
):
    from backend.app import main
    from backend.app.services.interview_engine import evaluate_with_mock

    monkeypatch.setattr(settings, "ai_provider", "ollama")
    monkeypatch.setattr(main, "MAX_INTERVIEW_QUESTIONS", 2)
    generation_calls = []

    def generate_question(role, experience, difficulty, resume_text="", history=None, avoid_questions=None):
        generation_calls.append({
            "history": list(history or []),
            "avoid": list(avoid_questions or []),
        })
        if not history:
            return "How do you approach debugging a new backend issue?"
        return f"How did you verify the result from your answer about {history[-1]['answer']}?"

    monkeypatch.setattr(main, "generate_interview_question", generate_question)
    monkeypatch.setattr(
        main,
        "evaluate_answer",
        lambda question, answer, **kwargs: evaluate_with_mock(question, answer),
    )
    created = client.post(
        "/api/v1/interviews",
        headers=auth_headers,
        json={
            "role": "Backend Developer",
            "experience": "1–3 Years",
            "difficulty": "Intermediate",
            "mode": "text",
        },
    )
    session_id = created.json()["id"]

    started = client.post(
        f"/api/v1/interviews/{session_id}/start", headers=auth_headers
    )
    first_answer = "I used request tracing to find a slow database query."
    next_step = client.post(
        f"/api/v1/interviews/{session_id}/answers",
        headers=auth_headers,
        json={"answer": first_answer},
    )
    resumed = client.get(
        f"/api/v1/interviews/{session_id}", headers=auth_headers
    )
    final_step = client.post(
        f"/api/v1/interviews/{session_id}/answers",
        headers=auth_headers,
        json={"answer": "I compared query timings before and after the change."},
    )

    assert started.json()["question"] == "How do you approach debugging a new backend issue?"
    assert next_step.json()["question_number"] == 2
    assert first_answer in generation_calls[1]["history"][-1]["answer"]
    assert next_step.json()["question"] == resumed.json()["current_prompt"]
    assert generation_calls[1]["avoid"] == [started.json()["question"]]
    assert final_step.json()["status"] == "completed"
    assert len(generation_calls) == 2


def test_chat_interview_mode_uses_answer_based_follow_up_questions(
    client, auth_headers, monkeypatch
):
    from backend.app import main
    from backend.app.services.interview_engine import evaluate_with_mock

    monkeypatch.setattr(settings, "ai_provider", "ollama")
    monkeypatch.setattr(main, "MAX_INTERVIEW_QUESTIONS", 2)

    def generate_question(role, experience, difficulty, resume_text="", history=None, avoid_questions=None):
        if not history:
            return "How do you approach debugging a backend issue?"
        return f"How did you verify the result from your answer about {history[-1]['answer']}?"

    monkeypatch.setattr(main, "generate_interview_question", generate_question)
    monkeypatch.setattr(
        main,
        "evaluate_answer",
        lambda question, answer, **kwargs: evaluate_with_mock(question, answer),
    )
    created = client.post(
        "/api/v1/interviews",
        headers=auth_headers,
        json={
            "role": "Backend Developer",
            "experience": "1–3 Years",
            "difficulty": "Intermediate",
            "mode": "chat",
        },
    )
    assert created.status_code == 201
    session_id = created.json()["id"]

    started = client.post(
        f"/api/v1/interviews/{session_id}/start", headers=auth_headers
    )
    answer = "I used tracing to locate the slow database query."
    next_step = client.post(
        f"/api/v1/interviews/{session_id}/answers",
        headers=auth_headers,
        json={"answer": answer},
    )
    resumed = client.get(
        f"/api/v1/interviews/{session_id}", headers=auth_headers
    )

    assert started.json()["question"] == "How do you approach debugging a backend issue?"
    assert next_step.json()["question"].endswith(answer + "?")
    assert resumed.json()["mode"] == "chat"
    assert resumed.json()["current_prompt"] == next_step.json()["question"]
    assert resumed.json()["answers"][0]["answer"] == answer

    final_step = client.post(
        f"/api/v1/interviews/{session_id}/answers",
        headers=auth_headers,
        json={"answer": "I compared query timings before and after the fix."},
    )
    report = client.get(
        f"/api/v1/interviews/{session_id}/report", headers=auth_headers
    )

    assert final_step.json()["status"] == "completed"
    assert report.status_code == 200
    assert report.json()["mode"] == "chat"
    assert len(report.json()["answers"]) == 2


def test_video_answer_transcription_is_local_and_never_saved_as_an_answer(
    client, auth_headers, monkeypatch
):
    from backend.app import main

    created = client.post(
        "/api/v1/interviews",
        headers=auth_headers,
        json={
            "role": "Data Analyst",
            "experience": "Fresher",
            "difficulty": "Beginner",
            "mode": "video",
        },
    ).json()
    session_id = created["id"]
    client.post(f"/api/v1/interviews/{session_id}/start", headers=auth_headers)
    received = {}

    def fake_transcription(audio, suffix):
        received["audio"] = audio
        received["suffix"] = suffix
        return "I would validate the data before presenting it."

    monkeypatch.setattr(main, "transcribe_audio", fake_transcription)
    response = client.post(
        f"/api/v1/interviews/{session_id}/transcribe",
        headers=auth_headers,
        files={"file": ("answer.webm", b"temporary audio", "audio/webm")},
    )

    assert response.status_code == 200
    assert response.json() == {
        "transcript": "I would validate the data before presenting it.",
        "model": "whisper-base.en",
        "offline": True,
    }
    assert received == {"audio": b"temporary audio", "suffix": ".webm"}
    detail = client.get(f"/api/v1/interviews/{session_id}", headers=auth_headers)
    assert detail.json()["answers"] == []


def test_transcription_rejects_nonvideo_interviews_and_oversized_audio(client, auth_headers):
    text_interview = client.post(
        "/api/v1/interviews",
        headers=auth_headers,
        json={
            "role": "Data Analyst",
            "experience": "Fresher",
            "difficulty": "Beginner",
            "mode": "text",
        },
    ).json()
    response = client.post(
        f"/api/v1/interviews/{text_interview['id']}/transcribe",
        headers=auth_headers,
        files={"file": ("answer.webm", b"audio", "audio/webm")},
    )
    assert response.status_code == 409

    video_interview = client.post(
        "/api/v1/interviews",
        headers=auth_headers,
        json={
            "role": "Data Analyst",
            "experience": "Fresher",
            "difficulty": "Beginner",
            "mode": "video",
        },
    ).json()
    session_id = video_interview["id"]
    client.post(f"/api/v1/interviews/{session_id}/start", headers=auth_headers)
    oversized = client.post(
        f"/api/v1/interviews/{session_id}/transcribe",
        headers=auth_headers,
        files={"file": ("answer.webm", b"x" * (20 * 1024 * 1024 + 1), "audio/webm")},
    )
    assert oversized.status_code == 413


def test_transcription_uses_a_temporary_file_and_removes_it(monkeypatch):
    from pathlib import Path
    from types import SimpleNamespace

    from backend.app.services import transcription

    recorded = {}

    class FakeModel:
        def transcribe(self, audio_path, **options):
            recorded["path"] = Path(audio_path)
            recorded["options"] = options
            assert recorded["path"].read_bytes() == b"audio bytes"
            return iter([SimpleNamespace(text=" Local transcript. ")]), None

    monkeypatch.setattr(transcription, "_get_model", lambda: FakeModel())
    transcript = transcription.transcribe_audio(b"audio bytes", ".webm")

    assert transcript == "Local transcript."
    assert recorded["options"]["language"] == "en"
    assert recorded["options"]["vad_filter"] is True
    assert not recorded["path"].exists()


def test_partial_transcription_allows_silence_while_final_transcription_rejects_it(
    client, auth_headers, monkeypatch
):
    from backend.app import main

    created = client.post(
        "/api/v1/interviews",
        headers=auth_headers,
        json={
            "role": "Data Analyst",
            "experience": "Fresher",
            "difficulty": "Beginner",
            "mode": "video",
        },
    ).json()
    session_id = created["id"]
    client.post(f"/api/v1/interviews/{session_id}/start", headers=auth_headers)
    monkeypatch.setattr(main, "transcribe_audio", lambda _audio, _suffix: "")
    upload = {"file": ("answer.webm", b"audio", "audio/webm")}

    partial = client.post(
        f"/api/v1/interviews/{session_id}/transcribe?partial=true",
        headers=auth_headers,
        files=upload,
    )
    final = client.post(
        f"/api/v1/interviews/{session_id}/transcribe",
        headers=auth_headers,
        files=upload,
    )

    assert partial.status_code == 200
    assert partial.json()["transcript"] == ""
    assert final.status_code == 422


def test_interview_and_resume_are_private_to_their_owner(client, auth_headers):
    interview = client.post(
        "/api/v1/interviews",
        headers=auth_headers,
        json={
            "role": "Data Analyst",
            "experience": "1–3 Years",
            "difficulty": "Intermediate",
            "mode": "text",
        },
    ).json()
    other = client.post(
        "/api/v1/auth/register",
        json={"name": "Sam Other", "email": "sam@example.com", "password": "secure-pass-456"},
    )
    other_headers = {"Authorization": f"Bearer {other.json()['access_token']}"}
    response = client.get(f"/api/v1/interviews/{interview['id']}", headers=other_headers)
    assert response.status_code == 404
    assert client.get("/api/v1/resumes/999", headers=other_headers).status_code == 404


def test_history_can_be_deleted_individually_and_cleared_for_owner_only(client, auth_headers):
    payload = {
        "role": "Data Analyst",
        "experience": "Fresher",
        "difficulty": "Beginner",
        "mode": "text",
    }
    first = client.post("/api/v1/interviews", headers=auth_headers, json=payload).json()
    second = client.post("/api/v1/interviews", headers=auth_headers, json=payload).json()
    client.post(f"/api/v1/interviews/{first['id']}/start", headers=auth_headers)
    client.post(f"/api/v1/interviews/{first['id']}/skip", headers=auth_headers)

    other_user = client.post(
        "/api/v1/auth/register",
        json={"name": "Sam Other", "email": "sam@example.com", "password": "secure-pass-456"},
    ).json()
    other_headers = {"Authorization": f"Bearer {other_user['access_token']}"}
    other = client.post(
        "/api/v1/interviews", headers=other_headers, json=payload
    ).json()

    deleted = client.delete(f"/api/v1/interviews/{first['id']}", headers=auth_headers)
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/interviews/{first['id']}", headers=auth_headers).status_code == 404
    assert [item["id"] for item in client.get("/api/v1/interviews", headers=auth_headers).json()] == [second["id"]]

    cleared = client.delete("/api/v1/interviews", headers=auth_headers)
    assert cleared.status_code == 204
    assert client.get("/api/v1/interviews", headers=auth_headers).json() == []
    assert [item["id"] for item in client.get("/api/v1/interviews", headers=other_headers).json()] == [other["id"]]


def test_resume_parser_only_extracts_present_details():
    from backend.app.services.resume_parser import parse_resume

    parsed = parse_resume(
        "Jordan Lee\njordan@example.com\nPython, FastAPI\n"
        "Built a data dashboard project\nBSc Computer Science"
    )
    assert parsed["name"] == "Jordan Lee"
    assert parsed["email"] == "jordan@example.com"
    assert "python" in parsed["skills"]
    assert parsed["certifications"] == []


def test_docx_upload_extracts_details_and_saves_candidate_corrections(client, auth_headers):
    document = Document()
    document.add_paragraph("Asha Patel")
    document.add_paragraph("asha@example.com")
    document.add_paragraph("Python, FastAPI")
    content = BytesIO()
    document.save(content)

    uploaded = client.post(
        "/api/v1/resumes",
        headers=auth_headers,
        files={"file": ("asha.docx", content.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert uploaded.status_code == 201
    resume = uploaded.json()
    assert resume["parsed_data"]["email"] == "asha@example.com"
    assert "python" in resume["parsed_data"]["skills"]

    corrected = {**resume["parsed_data"], "name": "Asha P."}
    updated = client.patch(
        f"/api/v1/resumes/{resume['id']}",
        headers=auth_headers,
        json={"parsed_data": corrected},
    )
    assert updated.status_code == 200
    assert updated.json()["parsed_data"]["name"] == "Asha P."


def test_resume_upload_rejects_bad_extension_and_oversized_file(client, auth_headers, monkeypatch):
    unsupported = client.post(
        "/api/v1/resumes",
        headers=auth_headers,
        files={"file": ("resume.txt", b"plain text", "text/plain")},
    )
    assert unsupported.status_code == 415

    monkeypatch.setattr(settings, "max_upload_mb", 1)
    oversized = client.post(
        "/api/v1/resumes",
        headers=auth_headers,
        files={"file": ("resume.docx", b"x" * (1024 * 1024 + 1), "application/octet-stream")},
    )
    assert oversized.status_code == 413


