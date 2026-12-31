import json

import pytest

from backend.app.core.config import settings
from backend.app.services import interview_engine
from backend.app.services.evaluation_knowledge import DOCUMENTS
from backend.app.services.interview_engine import AIProviderError


class FakeResponse:
    def __init__(self, response):
        self.response = response

    def raise_for_status(self):
        pass

    def json(self):
        return {"response": self.response}


@pytest.fixture(autouse=True)
def stub_local_rag(monkeypatch):
    def retrieve(role, question, answer, limit=3):
        matching = [document for document in DOCUMENTS if role in document.roles]
        return matching[:limit]

    monkeypatch.setattr(interview_engine, "retrieve_evaluation_context", retrieve)


def test_ollama_repairs_invalid_json_once_and_validates_evidence(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "ollama")
    monkeypatch.setattr(settings, "ollama_model", "llama3.2:1b")
    outputs = [
        "not-json",
        json.dumps({
            "dimensions": {
                "technical_correctness": 60,
                "relevance": 70,
                "reasoning": 65,
                "structure": 70,
                "practical_examples": 65,
            },
            "evidence": ["I used a test", "invented quote"],
            "correct_points": ["Mentioned testing."],
            "missing_points": ["Explain the result."],
            "incorrect_points": [],
            "improvement_tip": "Explain why the test mattered.",
            "stronger_answer": "I used a test to verify the result.",
        }),
    ]
    calls = []

    def fake_post(url, json, timeout):
        calls.append(json)
        return FakeResponse(outputs.pop(0))

    monkeypatch.setattr(interview_engine.httpx, "post", fake_post)
    feedback = interview_engine.evaluate_answer(
        "How did you debug it?",
        "I used a test to verify the result.",
        role="Python Developer",
        experience="1–3 Years",
        difficulty="Intermediate",
    )
    assert len(calls) == 2
    assert "Role: Python Developer" in calls[0]["prompt"]
    assert "Retrieved rubric references:" in calls[0]["prompt"]
    assert "Python: data structures and testing" in calls[0]["prompt"]
    assert calls[0]["options"]["num_predict"] == 128
    assert calls[1]["options"]["num_predict"] == 128
    assert feedback.provider == "ollama:llama3.2:1b"
    assert feedback.evaluation_method == "ollama-rag"
    assert "Python: data structures and testing" in feedback.sources
    assert feedback.evidence == ["I used a test"]


def test_llm_generates_one_question_using_recent_answers(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "ollama")
    monkeypatch.setattr(settings, "ollama_model", "llama3.2:1b")
    calls = []
    output = json.dumps({
        "question": "How did you verify the result of that database optimization?"
    })

    def fake_post(url, json, timeout):
        calls.append(json)
        return FakeResponse(output)

    monkeypatch.setattr(interview_engine.httpx, "post", fake_post)
    question = interview_engine.generate_interview_question(
        role="Backend Developer",
        experience="1–3 Years",
        difficulty="Intermediate",
        history=[{
            "question": "Tell me about a backend problem you solved?",
            "answer": "I optimized a slow database query.",
        }],
        avoid_questions=["Tell me about a backend problem you solved?"],
    )

    assert question.startswith("How did you verify")
    assert "I optimized a slow database query." in calls[0]["prompt"]
    assert "Questions already asked:" in calls[0]["prompt"]
    assert "Retrieved role notes:" not in calls[0]["prompt"]


def test_llm_generates_a_standalone_question_after_a_skipped_turn(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "ollama")
    monkeypatch.setattr(settings, "ollama_model", "llama3.2:1b")
    skipped_question = "Tell me about your experience with Python?"
    outputs = [
        json.dumps({"question": skipped_question}),
        json.dumps({"question": "How would you test a Python API that uses an external service?"}),
    ]
    calls = []

    def fake_post(url, json, timeout):
        calls.append(json)
        return FakeResponse(outputs.pop(0))

    monkeypatch.setattr(interview_engine.httpx, "post", fake_post)
    question = interview_engine.generate_interview_question(
        role="Python Developer",
        experience="Fresher",
        difficulty="Intermediate",
        avoid_questions=[skipped_question],
    )

    assert question == "How would you test a Python API that uses an external service?"
    assert len(calls) == 2
    assert "previous question was skipped" in calls[0]["prompt"].lower()
    assert "previous question was skipped" in calls[1]["prompt"].lower()


def test_llm_repairs_a_followup_that_ignores_the_candidate_answer(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "ollama")
    monkeypatch.setattr(settings, "ollama_model", "llama3.2:1b")
    outputs = [
        json.dumps({"question": "How do you improve API reliability?"}),
        json.dumps({"question": "How did you measure the slow database query?"}),
    ]
    calls = []

    def fake_post(url, json, timeout):
        calls.append(json)
        return FakeResponse(outputs.pop(0))

    monkeypatch.setattr(interview_engine.httpx, "post", fake_post)
    answer = "I used request tracing to identify a slow database query."
    question = interview_engine.generate_interview_question(
        role="Backend Developer",
        experience="1–3 Years",
        difficulty="Intermediate",
        history=[{
            "question": "How did you investigate the issue?",
            "answer": answer,
        }],
        avoid_questions=["How did you investigate the issue?"],
    )

    assert question == "How did you measure the slow database query?"
    assert len(calls) == 2
    assert answer in calls[1]["prompt"]


def test_llm_repairs_a_repeated_question_after_a_vague_chat_answer(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "ollama")
    monkeypatch.setattr(settings, "ollama_model", "llama3.2:1b")
    previous_question = (
        "What do you think is the most challenging part of learning a new "
        "programming language, and how do you plan to overcome it?"
    )
    answer = "nothing is challeneging for me"
    outputs = [
        json.dumps({"question": previous_question}),
        json.dumps({"question": "What makes learning a new language feel straightforward to you?"}),
    ]
    calls = []

    def fake_post(url, json, timeout):
        calls.append(json)
        return FakeResponse(outputs.pop(0))

    monkeypatch.setattr(interview_engine.httpx, "post", fake_post)
    question = interview_engine.generate_interview_question(
        role="Python Developer",
        experience="Fresher",
        difficulty="Intermediate",
        history=[{"question": previous_question, "answer": answer}],
        avoid_questions=[previous_question],
    )

    assert question == "What makes learning a new language feel straightforward to you?"
    assert len(calls) == 2
    assert "brief or unclear" in calls[0]["prompt"]
    assert answer in calls[1]["prompt"]
    assert "brief or unclear" in calls[1]["prompt"]


def test_ollama_repairs_feedback_missing_a_required_dimension(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "ollama")
    monkeypatch.setattr(settings, "ollama_model", "llama3.2:1b")
    incomplete = {
        "dimensions": {
            "technical_correctness": 70,
            "relevance": 70,
            "structure": 70,
            "practical_examples": 70,
        },
        "evidence": [],
        "correct_points": [],
        "missing_points": [],
        "incorrect_points": [],
        "improvement_tip": "Add detail.",
        "stronger_answer": "A stronger answer.",
    }
    complete = {
        **incomplete,
        "dimensions": {**incomplete["dimensions"], "reasoning": 70},
    }
    outputs = [json.dumps(incomplete), json.dumps(complete)]
    monkeypatch.setattr(
        interview_engine.httpx,
        "post",
        lambda url, json, timeout: FakeResponse(outputs.pop(0)),
    )

    feedback = interview_engine.evaluate_answer("Question", "Candidate answer.")

    assert feedback.dimensions.reasoning == 70


def test_ollama_requires_a_preinstalled_model(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "ollama")
    monkeypatch.setattr(settings, "ollama_model", "")
    with pytest.raises(AIProviderError, match="already installed"):
        interview_engine.evaluate_answer("Question", "Answer")


def test_ollama_caps_example_score_when_answer_has_no_concrete_example(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "ollama")
    monkeypatch.setattr(settings, "ollama_model", "llama3.2:1b")
    output = json.dumps({
        "score": 100,
        "dimensions": {
            "technical_correctness": 100,
            "relevance": 100,
            "reasoning": 100,
            "structure": 100,
            "practical_examples": 100,
        },
        "evidence": ["I would validate input"],
        "correct_points": ["Mentions input validation."],
        "missing_points": ["No concrete example."],
        "incorrect_points": [],
        "improvement_tip": "Add a specific example.",
        "stronger_answer": "I would validate input and test edge cases.",
        "provider": "untrusted",
    })
    monkeypatch.setattr(
        interview_engine.httpx,
        "post",
        lambda url, json, timeout: FakeResponse(output),
    )

    feedback = interview_engine.evaluate_answer(
        "How would you validate a request?",
        "I would validate input and return a clear error.",
    )

    assert feedback.dimensions.practical_examples == 35
    assert feedback.score == 90.2


def test_mock_provider_is_marked(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "mock")
    feedback = interview_engine.evaluate_answer("Question", "I tested an example.")
    assert feedback.provider == "local-mock"
