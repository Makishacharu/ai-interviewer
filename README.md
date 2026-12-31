# AI Interview Platform

A local-first interview practice app built with React, TypeScript, FastAPI, SQLite, ChromaDB, and Ollama. It supports account registration, resume parsing, optional candidate profiles, role and interview setup with selectable 5–30 minute limits, one-at-a-time LLM-generated adaptive questions, LLM answer evaluation grounded by local RAG retrieval, text/chat/voice interview sessions, deletable history, and PDF reports.

## Requirements

- Python 3.11
- Node.js 18+
- Ollama with `llama3.2:1b` (question generation and evaluation) and `all-minilm` (local embeddings) installed

No model is downloaded automatically. New interviews use the local Ollama model configured by `AI_PROVIDER=ollama` and `OLLAMA_MODEL=llama3.2:1b` to write the first question and adapt each next question to the candidate's recent answers. Ollama also evaluates each answer. ChromaDB searches the local role notes using embeddings from `OLLAMA_EMBEDDING_MODEL=all-minilm`. Ollama must be installed, both models must be available, and its service must be running. If a model or service is unavailable, the API reports an error rather than silently switching modes. For fixed question banks and heuristic feedback, set `AI_PROVIDER=mock`. On a memory-limited computer, use small models and close other memory-heavy applications first.

## Run on Windows

From the project directory:

```powershell
Copy-Item .env.example .env
py -3.11 -m venv backend\.venv
.\backend\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
python -c "from faster_whisper import WhisperModel; WhisperModel('base.en', device='cpu', compute_type='int8')"
ollama pull all-minilm
python -m uvicorn backend.app.main:app --reload
```

In another PowerShell window:

```powershell
Set-Location frontend
npm install
npm run dev
```

Open http://localhost:5173. The API and interactive docs are at http://localhost:8000 and http://localhost:8000/docs.

For a fresh local development secret, replace `SECRET_KEY` in `.env` with a random value. Resume files and the SQLite database stay outside the frontend's public assets. Uploaded documents are limited to 5 MB and are only accessible to their owner.

## Tests

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests
Set-Location frontend
npm run build
```

## Scope and privacy notes

- Ollama generates the opening question and each next question after the candidate responds, using the role, experience level, difficulty, resume excerpt, recent conversation, and previously asked questions. Each session is capped at 16 questions or the chosen time limit.
- Chat interview mode presents the same turn-by-turn question flow as a conversation: the candidate replies, then Maya asks a relevant next question. It does not take actions outside the interview. After the final turn or when the candidate ends the session, the app opens the structured interview report.
- Ollama also evaluates submitted answers using a structured rubric and returns dimension scores, answer evidence, strengths, gaps, an improvement tip, and a stronger-answer example.
- ChromaDB stores a small built-in role rubric library locally. An Ollama embedding model turns role notes and each search query into vectors; Chroma retrieves the closest role-relevant notes and those notes are added to the LLM prompt (retrieval-augmented generation, or RAG). Retrieved note titles appear with feedback. The corpus is guidance, not an exhaustive or authoritative answer key.
- A deterministic heuristic evaluator remains available with `AI_PROVIDER=mock` for offline flow testing. It is not an LLM and does not use RAG.
- AI feedback scores answer content only. It does not evaluate face, voice identity, accent, gender, or personality; it is not a hiring decision and cannot guarantee factual correctness.
- Video mode requires camera and microphone access before continuing. It shows Maya, a fictional AI interviewer represented by a professional portrait photo from [Unsplash](https://unsplash.com/license), beside the candidate's live camera preview. Choose **Start voice interview** to hear her introduction and first question; she reads each next question aloud and then records the candidate's spoken answer.
- In Chat mode, the local Ollama model uses the candidate's recent answers to generate follow-up questions. With `AI_PROVIDER=mock`, the app uses the fixed question flow and heuristic feedback for offline testing.
- Interview duration can be selected in five-minute increments from 5 to 30 minutes. The room counts down from the chosen limit and ends the session when time expires.
- Candidate profile fields such as location, target role, education, skills, and professional links are optional. Saved profile details stay in the local database and are only available to the signed-in account.
- Spoken answers are transcribed locally by the backend with the offline Whisper `base.en` English model. The transcript updates every few seconds while the candidate speaks and is finalized for review after recording stops. Audio is sent only to this app's local backend, processed from a temporary file, and deleted after transcription; camera video is not uploaded or saved. Video mode will not accept typed-only answers.
- Chroma's persistent vector files are stored in `backend/storage/chroma` by default. The vector collection contains the built-in role notes, not candidate answers or resumes. Those are sent only to the local Ollama service as prompt context during a question or feedback request.
- Whisper `base.en` must be downloaded once during setup while internet is available; the command above caches the model. Transcription loads it lazily for CPU/int8 use; close other memory-intensive local AI models if your system has limited RAM. Camera, microphone, and browser speech playback support are required for video mode.
- Maya's portrait indicator pulses while speech is playing; it does not have lip-sync. Her speech uses an available English browser/OS voice, preferring a feminine-sounding voice where one is installed.
- Camera video stays in the browser. Microphone audio is sent to the local backend only for transcription and is deleted after processing.
- This is a practice tool, not an automated hiring decision system.
- Email-based password recovery and persistent interview preference settings are not included in this local baseline.
