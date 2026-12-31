# Build progress

## Completed in this pass

- Audited the Windows runtime and installed the missing Python 3.11 runtime.
- Added React + TypeScript + Vite + Tailwind frontend and FastAPI + SQLAlchemy + SQLite backend.
- Implemented account registration/login, password hashing, bearer tokens, private resume and interview ownership, and validated PDF/DOCX extraction.
- Implemented role/experience/difficulty/mode setup, with no interview questions returned until a mode is selected and the session is started.
- Implemented a shared text/video interview API, answer history, transparent mock feedback, score report, and PDF export.
- Added an opt-in Ollama provider for a model already installed locally. It uses structured output validation, one repair attempt, answer-evidence validation, and explicit error responses. No model is downloaded.
- Implemented responsive practice and history screens, editable extracted resume fields, browser speech synthesis, required video camera/microphone permissions, and a professional female portrait photo for the fictional AI interviewer.
- Video mode now blocks the interview room until both camera and microphone are granted. A live candidate preview stays visible; voice answers are transcribed and must be reviewed before submission.
- Video interview voice control introduces Maya, reads each question aloud, records microphone audio, and periodically updates a live transcript using the locally installed Whisper Tiny English model. Stopping the recording finalizes the transcript for review; audio is held in a temporary backend file and deleted after processing.
- Implemented editable parsed resume name, email, skills, education, experience, projects, and certifications.
- Added backend tests, frontend build configuration, Windows run instructions, and explicit local environment audit.

## Deliberate limitations

- Evaluation defaults to a deterministic local mock and is explicitly labeled heuristic; it does not claim to verify technical correctness. Ollama integration is opt-in and still needs a measured local-model run.
- Ollama models were inspected but not downloaded or loaded.
- Browser MediaRecorder support is required for voice answers. Camera and microphone are mandatory for video mode and are stopped on room exit; camera video is not uploaded, and temporary audio files are deleted after local transcription.
- The interviewer portrait's status halo pulses during speech playback; phoneme-level lip-sync has not been implemented. System/browser voice availability varies.
- Email-based password recovery, settings persistence, detailed real AI-derived strengths/weaknesses, and interview question tuning by experience/difficulty remain future work rather than simulated success.

## Validation status

- Backend: 14 tests passed, including live/final transcription behavior, authorization, upload limits, temporary-file cleanup, registration/login, ownership checks, interview progression, report/PDF, and Ollama validation/repair.
- Frontend: TypeScript check and Vite production build passed.
- npm audit: 0 known vulnerabilities.
- Python pip check: no broken requirements; the cached Whisper Tiny model loaded successfully in local-only mode.
- Live API health and frontend HTTP checks passed. Browser registration and the text-interview-to-feedback/report flow were exercised.
- Browser camera, microphone, MediaRecorder, and audio-to-mouth synchronization have not been independently hardware-tested. Browser preview and voice controls were visually checked.
