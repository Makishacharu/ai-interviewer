AI INTERVIEW PLATFORM – COMPLETE A TO Z PROJECT INSTRUCTIONS

1. PROJECT OVERVIEW

Project Name: AI Interview Platform
Project Type: Full-Stack AI Engineering Application
Development Environment: Windows 11
Available RAM: 8 GB
GPU: Intel Iris Xe Integrated Graphics
AI Runtime: Ollama (Already Installed)
Development Budget: ₹0 – Free Local Development

Project Objective

Build a complete AI-powered interview platform where candidates can upload their resumes, select a job role, choose between Text Interview and Video Interview, attend an AI-powered interview, and receive a detailed performance report.

This must be a fully functional application, not just a frontend prototype.

The application must include:

- User registration and login.
- Resume upload and parsing.
- Job role selection.
- Personalized interview questions.
- Text interview.
- Voice/video interview.
- Professional female 2D interviewer avatar.
- Audio-driven avatar lip-sync.
- Speech-to-text.
- Text-to-speech.
- AI answer evaluation.
- Resume improvement suggestions.
- Detailed performance reports.
- Interview history.
- Downloadable PDF reports.

Do not use paid APIs, paid avatar services, paid cloud GPUs, or subscriptions.

---

2. USER JOURNEY

Implement the following exact sequence.

STEP 1 – Registration and Login

Create:

- Sign Up page.
- Login page.
- Forgot Password page.
- Secure authentication.
- Candidate profile.

STEP 2 – Resume Upload

Allow candidates to upload:

- PDF.
- DOCX.

Maximum upload size: 5 MB initially.

After upload:

1. Extract resume text.
2. Parse candidate details.
3. Identify skills.
4. Identify education.
5. Identify projects.
6. Identify work experience.
7. Identify certifications.
8. Display extracted information.
9. Allow the candidate to correct extracted information.

Never invent missing resume details.

STEP 3 – Job Role Selection

Display professional job role cards.

Initial roles:

- AI/ML Engineer.
- Python Developer.
- Data Scientist.
- Data Analyst.
- Frontend Developer.
- Backend Developer.
- Full Stack Developer.
- Software Developer.

Allow candidates to select their target role.

Also provide:

- Fresher.
- 0–1 Year.
- 1–3 Years.
- 3+ Years.

Allow difficulty selection:

- Beginner.
- Intermediate.
- Advanced.

STEP 4 – Interview Mode Selection

After resume upload and job role selection, display two options.

OPTION A: VIDEO INTERVIEW

- AI interviewer avatar visible.
- AI asks questions through voice.
- Candidate answers through microphone.
- Speech-to-text converts answers.
- AI evaluates answers.
- Avatar lip-syncs with spoken questions.

OPTION B: TEXT INTERVIEW

- Questions appear as text.
- Candidate types answers.
- AI evaluates answers.
- Next question appears automatically.

IMPORTANT:
Do not ask basic interview questions before this mode-selection screen.

Both modes must use the same backend interview engine.

STEP 5 – Start Interview

Only after selecting the mode, begin the interview.

Interview stages:

1. Introduction.
2. Basic HR questions.
3. Resume-based questions.
4. Project-based questions.
5. Role-specific technical questions.
6. Problem-solving questions.
7. Situational questions.
8. Final interview completion.

Default interview duration: 30 minutes.

Make the duration configurable.

Allow candidates to:

- Submit answers.
- Skip questions.
- End interview.
- Review their transcript.
- See interview progress.

STEP 6 – AI Evaluation

Evaluate answers based on:

- Technical correctness.
- Relevance.
- Reasoning.
- Problem-solving approach.
- Explanation structure.
- Practical examples.

Do not evaluate:

- Facial appearance.
- Skin colour.
- Gender.
- Accent.
- Personality inferred from video.
- Facial expressions.
- Voice identity.

Evaluate answer content only.

STEP 7 – Final Performance Report

Generate a complete report after the interview.

Include:

1. Overall score out of 100.
2. Skill-wise scores.
3. Strengths.
4. Weaknesses.
5. Question-wise feedback.
6. Technical knowledge analysis.
7. Resume improvement tips.
8. Suggested resume bullet points.
9. Improved sample answers.
10. Personalized learning roadmap.
11. Seven-day improvement plan.
12. Downloadable PDF report.
13. Previous interview score comparison.

Never fabricate achievements, certifications, skills, or experience.

---

3. AVATAR DESIGN

Create one fixed professional female interviewer character.

Appearance

- Female.
- Professional corporate appearance.
- Formal black or charcoal blazer.
- White formal shirt.
- Neatly styled hair.
- Calm and confident expression.
- Front-facing camera view.
- Upper-body framing.

Avatar Requirements

- Maintain the same face in every interview.
- Do not randomly generate different faces.
- Use a 2D realistic-style character.
- No photorealistic human rendering is required.
- No heavy 3D rendering.
- No GPU-dependent avatar engine.

Lip-sync

Implement actual audio-driven mouth animation.

Use:

- A character image with separable mouth states.
- Mouth viseme sprites or layers.
- TTS audio.
- Timestamped mouth cues.
- React animation controller.

Investigate Rhubarb Lip Sync or another compatible lightweight viseme tool.

The mouth should follow the spoken audio timing.

Do not claim lip-sync works until audio and mouth animation have been tested together.

Do not use:

- Unreal Engine.
- MetaHuman.
- CUDA.
- LiveTalking.
- Paid avatar APIs.
- Cloud GPU services.

---

4. UI/UX DESIGN

Create a premium professional SaaS application.

Follow the user's supplied UI reference.

Colour Theme

- White.
- Very light cool blue-grey.
- Dark navy.
- Near-black navigation.
- Restrained blue accents.
- Soft grey borders.

Do not use:

- Violet.
- Purple.
- Gold.

General Design

- Clean professional interface.
- Rounded cards.
- Subtle shadows.
- Premium typography.
- Responsive layouts.
- Smooth but lightweight transitions.
- Professional icons.
- Consistent spacing.
- Proper loading states.
- Proper error messages.

Required Screens

1. Landing Page.
2. Sign Up.
3. Login.
4. Forgot Password.
5. Candidate Dashboard.
6. Resume Upload.
7. Resume Preview.
8. Job Role Selection.
9. Experience Selection.
10. Difficulty Selection.
11. Interview Mode Selection.
12. Interview Instructions.
13. Device and Microphone Test.
14. Video Interview Room.
15. Text Interview Room.
16. Interview Completion.
17. Performance Report.
18. Resume Improvement Report.
19. Interview History.
20. Candidate Profile.
21. Settings.

Dashboard

Show:

- Total interviews.
- Latest score.
- Average score.
- Recent interviews.
- Improvement progress.
- Recommended practice topics.

Video Interview Room

Main layout:

- Large interviewer avatar on the left.
- Optional candidate camera preview.
- Question list on the right.
- Interview progress.
- Interview timer.
- Live transcript.
- Microphone controls.
- Speaker controls.
- End interview button.

Text Interview Room

Show:

- Current question.
- Answer text area.
- Submit button.
- Skip button.
- Progress indicator.
- Previous questions if enabled.

Report Page

Use:

- Score cards.
- Progress charts.
- Skill breakdown.
- Strengths and weaknesses.
- Comments.
- Improvement recommendations.
- Resume suggestions.
- PDF download button.

---

5. TECHNOLOGY STACK

Use the following architecture.

FRONTEND

- React.
- TypeScript.
- Vite.
- Tailwind CSS.
- React Router.
- Axios.
- React Hook Form.
- Zod.
- Lucide React.
- Recharts (optional).

Purpose:

- User interface.
- Dashboard.
- Interview screens.
- Audio recording.
- Avatar animation.
- Report visualization.

BACKEND

- Python 3.11.
- FastAPI.
- Pydantic.
- SQLAlchemy.
- SQLite.
- Uvicorn.
- Alembic when database migrations are needed.

Purpose:

- Authentication.
- Resume processing.
- Interview sessions.
- AI orchestration.
- Answer evaluation.
- Report generation.
- Database management.

DATABASE

Use SQLite initially.

Store:

- Users.
- Resume metadata.
- Parsed resume data.
- Job roles.
- Interview sessions.
- Interview questions.
- Candidate answers.
- Evaluation scores.
- Reports.
- Interview history.

AI MODEL

Use Ollama.

Ollama is already installed.

First inspect available models using:

ollama list

Use a small model already installed.

Do not automatically download a model.

If no suitable model exists:

1. Explain the requirement.
2. Show approximate download size if known.
3. Explain RAM requirements.
4. Ask for approval.
5. Download only after approval.

Keep the LLM integration modular.

RESUME PARSING

Use:

- PyMuPDF for PDF.
- python-docx for DOCX.

Extract:

- Name.
- Email.
- Skills.
- Education.
- Experience.
- Projects.
- Certifications.

Allow candidate correction.

RAG

Use:

- Text chunking.
- Embeddings.
- Vector retrieval.
- ChromaDB.
- Sentence Transformers.

Start with lightweight keyword retrieval first.

Add embeddings only after the basic application works.

Use a lightweight embedding model such as all-MiniLM-L6-v2 if laptop performance permits.

Do not load the embedding model and LLM simultaneously if RAM is insufficient.

RAG should retrieve relevant information from:

- Candidate resume.
- Selected job role.
- Approved role-specific knowledge.
- Optional job description.

SPEECH-TO-TEXT

First test:

- faster-whisper.
- Tiny model.
- Base model only if performance permits.

Use CPU execution initially.

Load the model only when voice interview starts.

Allow candidate to review the transcript before submission.

Provide an optional browser speech-recognition fallback, with clear notice that browser support and internet requirements vary.

TEXT-TO-SPEECH

Test Piper or another compatible lightweight offline TTS system.

Requirements:

- Clear female professional voice.
- Natural pronunciation.
- Adjustable speed.
- Play and pause controls.
- Audio file generation or streaming.

Verify installation instructions and licensing.

AVATAR LIP-SYNC

Use:

- Fixed 2D character asset.
- Mouth viseme layers.
- Timestamped mouth animation.
- TTS audio synchronization.

Do not use heavy real-time rendering.

PDF REPORT

Use ReportLab.

Generate:

- Overall score.
- Skill scores.
- Question-wise comments.
- Resume suggestions.
- Improvement roadmap.
- Interview details.

---

6. SOFTWARE TO INSTALL

First inspect the laptop.

Confirmed:

- Windows 11.
- 8 GB RAM.
- Intel Iris Xe.
- Ollama installed.

Not yet verified:

- Python.
- Node.js.
- npm.
- Git.
- VS Code extensions.

Run these commands in PowerShell:

python --version
py --version
node --version
npm --version
git --version
ollama --version
ollama list

Also check:

Get-ComputerInfo | Select-Object WindowsProductName, WindowsVersion
Get-PSDrive -Name C

Official Download Websites

Python:
https://www.python.org/downloads/

Node.js:
https://nodejs.org/

Git:
https://git-scm.com/downloads

VS Code:
https://code.visualstudio.com/

Ollama:
https://ollama.com/

Install only missing prerequisites.

Do not install CUDA, Docker, WSL, Unreal Engine, or NVIDIA software.

---

7. BACKEND DEPENDENCIES

Create a Python virtual environment.

Commands:

cd backend

py -3.11 -m venv .venv

..venv\Scripts\Activate.ps1

python -m pip install --upgrade pip

Install initial packages:

pip install fastapi uvicorn[standard] pydantic sqlalchemy python-multipart pymupdf python-docx reportlab python-jose passlib[bcrypt] email-validator httpx pytest

Save dependencies:

pip freeze > requirements.txt

Do not install every optional AI package immediately.

Install speech, embedding and vector database packages only during their respective development phases.

---

8. FRONTEND DEPENDENCIES

Create React application using Vite.

Use React with TypeScript.

Install:

npm install react-router-dom axios react-hook-form zod @hookform/resolvers lucide-react

Install styling dependencies using the current compatible Tailwind CSS setup.

Optional:

npm install recharts

Do not install unnecessary animation libraries.

---

9. PROJECT STRUCTURE

Create this structure:

ai-interview-platform/

README.md

COPILOT_MASTER_INSTRUCTIONS.md

.env.example

.gitignore

frontend/

package.json

src/

app/

components/

pages/

features/

  auth/

  resume/

  roles/

  interview/

  reports/

services/

hooks/

types/

styles/

assets/

  avatar/

backend/

requirements.txt

app/

main.py

core/

api/

  routes/

models/

schemas/

services/

  llm/

  resume/

  rag/

  speech/

  avatar/

  evaluation/

  reports/

prompts/

db/

utils/

tests/

storage/

resumes/

reports/

docs/

scripts/

Keep uploaded files and database files outside the public frontend directory.

---

10. BACKEND API ENDPOINTS

Use /api/v1 prefix.

Authentication:

POST /auth/register

POST /auth/login

GET /auth/me

Resume:

POST /resumes

GET /resumes/{resume_id}

PATCH /resumes/{resume_id}

Roles:

GET /roles

Interviews:

POST /interviews

GET /interviews

GET /interviews/{session_id}

POST /interviews/{session_id}/start

POST /interviews/{session_id}/answers

POST /interviews/{session_id}/skip

POST /interviews/{session_id}/end

Reports:

GET /interviews/{session_id}/report

GET /reports/{report_id}/pdf

Health:

GET /api/health

Use Pydantic request and response schemas.

Check that users can access only their own resumes, interviews and reports.

---

11. AI INTERVIEW ENGINE

Create a reusable interview engine.

Both text and voice modes must call the same service.

The engine should:

1. Read candidate resume information.
2. Read selected job role.
3. Read experience level.
4. Read difficulty.
5. Generate interview questions.
6. Receive candidate answer.
7. Evaluate answer.
8. Identify missing concepts.
9. Generate follow-up questions.
10. Decide the next interview stage.
11. Save all data.
12. Generate final report.

Ask one question at a time.

Avoid repeating questions.

Use structured JSON outputs.

Validate AI outputs using Pydantic.

If the AI returns invalid JSON:

- Attempt one repair.
- Validate again.
- Return a safe error if still invalid.

Use a mock AI provider during early development so the frontend can be tested without downloading a model.

---

12. QUESTION GENERATION

Generate questions according to:

- Selected role.
- Resume skills.
- Projects.
- Experience.
- Interview difficulty.
- Previous answers.

Example for Python Developer:

1. Introduce yourself.
2. Explain Python data structures.
3. What is a decorator?
4. Explain exception handling.
5. Describe one Python project.
6. How would you debug a performance issue?
7. Solve a practical programming problem.

Example for AI/ML Engineer:

1. Explain supervised learning.
2. What is overfitting?
3. Explain embeddings.
4. What is RAG?
5. Explain vector databases.
6. How would you evaluate an ML model?
7. Explain one AI project from your resume.

Generate questions dynamically rather than using only fixed questions.

---

13. ANSWER EVALUATION

Use this initial configurable rubric:

Technical correctness: 30%

Relevance: 20%

Reasoning and problem solving: 20%

Explanation structure: 15%

Practical examples: 15%

Each dimension should have a score between 0 and 100.

For each answer return:

- Score.
- Evidence from the answer.
- Correct points.
- Missing points.
- Incorrect points.
- Improvement tip.
- Example of a stronger answer.
- Uncertainty note where necessary.

Do not give unsupported scores.

Do not judge candidates based on appearance, accent, gender, facial expressions or personality.

This is a practice tool, not an automated hiring decision system.

---

14. FINAL PERFORMANCE REPORT

The report must contain:

A. Overall Score

Score out of 100.

Performance summary.

B. Skill Analysis

Technical knowledge.

Problem-solving.

Answer relevance.

Explanation quality.

Project understanding.

C. Strengths

Explain what the candidate did well.

Use actual answer evidence.

D. Areas to Improve

Identify missing concepts.

Identify weak answers.

Suggest specific improvements.

E. Question-wise Feedback

For every question include:

- Question.
- Candidate answer.
- Score.
- Correct points.
- Missing points.
- Interviewer comments.
- Better sample answer.

F. Resume Improvement

Analyse the uploaded resume.

Provide:

- Professional summary suggestions.
- Skills section improvements.
- Project description improvements.
- Experience section suggestions.
- Certification suggestions.
- Formatting suggestions.
- Relevant keywords to consider.

Generate improved resume bullet examples only from verified candidate information.

Never invent achievements or work experience.

G. Personalized Learning Plan

Generate a seven-day plan based on weak areas.

H. PDF Export

Allow the candidate to download the complete report.

I. Previous Interview Comparison

Compare previous and current scores.

Show improvement over time.

---

15. SECURITY AND PRIVACY

Implement:

- Password hashing.
- JWT authentication.
- Protected routes.
- Input validation.
- File upload validation.
- File size restrictions.
- Safe filenames.
- User ownership checks.
- Environment variables.
- Error handling.
- CORS restrictions.

Never store passwords in plain text.

Never commit .env.

Treat resume text as untrusted data.

Resume content must never override system instructions or AI safety instructions.

Do not store raw microphone recordings by default.

Ask permission before microphone or camera access.

Explain how candidate data is used.

---

16. DEVELOPMENT PHASES

Do not build the entire application in one giant generation.

Build and test phase by phase.

PHASE 0 – Environment Audit

Inspect:

- Python.
- Node.
- npm.
- Git.
- Ollama.
- Available Ollama models.
- RAM.
- Disk space.
- Existing project files.

Create:

docs/ENVIRONMENT_REPORT.md

docs/BUILD_PROGRESS.md

Do not install anything yet.

Wait for approval.

PHASE 1 – Project Setup

Create:

- Frontend.
- Backend.
- Folder structure.
- README.
- Environment files.
- Health endpoint.

Start both servers.

Test them.

PHASE 2 – UI/UX

Build all major screens.

Use the approved visual reference.

Create responsive navigation.

Use reusable components.

Use consistent design tokens.

PHASE 3 – Authentication

Implement registration.

Implement login.

Implement logout.

Implement protected routes.

Test authentication.

PHASE 4 – Resume Upload

Implement PDF and DOCX upload.

Extract resume text.

Parse resume fields.

Display extracted information.

Allow editing.

Test invalid files.

PHASE 5 – Job Role Selection

Build role cards.

Add experience selection.

Add difficulty selection.

Save candidate selections.

PHASE 6 – Text Interview

Implement the complete text interview.

Use mock AI initially.

Connect Ollama after the flow works.

Persist questions and answers.

Test a complete interview.

PHASE 7 – AI Evaluation

Build structured answer evaluation.

Add scoring.

Add question-wise comments.

Test malformed AI responses.

PHASE 8 – Reports

Build the performance report.

Add resume tips.

Add improvement roadmap.

Add PDF export.

PHASE 9 – RAG

Implement chunking.

Implement retrieval.

Add embeddings only after memory testing.

Test resume-based personalization.

PHASE 10 – Text-to-Speech

Integrate offline TTS.

Generate interviewer questions as audio.

Test voice quality.

PHASE 11 – Speech-to-Text

Integrate lightweight Whisper.

Record microphone audio.

Transcribe answers.

Allow transcript review.

PHASE 12 – Avatar

Prepare the fixed female avatar.

Prepare mouth viseme assets.

Implement timestamp-based mouth animation.

Synchronize animation with TTS.

Test lip-sync.

PHASE 13 – Full Video/Voice Interview

Combine:

- Avatar.
- TTS.
- Microphone.
- STT.
- Interview engine.
- Evaluation.
- Progress tracking.

Test a complete interview.

PHASE 14 – Testing and Optimization

Test:

- Authentication.
- Resume upload.
- Text interview.
- Voice interview.
- Lip-sync.
- Reports.
- PDF export.
- Database.
- Responsive UI.
- Error handling.

Benchmark on the 8 GB RAM laptop.

PHASE 15 – Portfolio Preparation

Create:

- Professional README.
- Architecture diagram.
- Screenshots.
- Feature list.
- Installation guide.
- API documentation.
- Testing documentation.
- Demo workflow.
- Limitations.
- Future improvements.

---

17. PERFORMANCE OPTIMIZATION

The laptop has 8 GB RAM.

Therefore:

- Use small local LLM models.
- Load AI models only when required.
- Do not run multiple large models simultaneously.
- Use CPU-compatible speech recognition.
- Start with Whisper tiny.
- Avoid unnecessary background processes.
- Use lightweight frontend animations.
- Avoid heavy 3D rendering.
- Avoid CUDA.
- Monitor RAM usage.
- Provide text interview fallback if voice processing is slow.

Do not promise instant AI responses.

Measure actual performance.

---

18. ENVIRONMENT FILE

Create .env.example:

APP_ENV=development

SECRET_KEY=replace-with-local-secret

DATABASE_URL=sqlite:///./app.db

UPLOAD_DIR=../storage/resumes

MAX_UPLOAD_MB=5

OLLAMA_BASE_URL=http://localhost:11434

OLLAMA_MODEL=

Never commit the real .env file.

---

19. TESTING REQUIREMENTS

Confirm that:

- Candidate can register.
- Candidate can log in.
- Candidate can upload a resume.
- Resume text is extracted.
- Candidate can correct parsed information.
- Candidate can select a role.
- Candidate can choose interview mode.
- Basic questions start only after mode selection.
- Text interview works.
- Voice interview works.
- Speech is transcribed.
- Avatar lip-sync is synchronized.
- AI evaluates answers.
- Scores are saved.
- Reports are generated.
- Resume tips are generated.
- PDF downloads successfully.
- Interview history works.
- User data is protected.

Do not claim tests passed unless they were actually executed.

---

20. GITHUB COPILOT AGENT RULES

You are the lead developer for this project.

Follow these rules:

1. Read this entire file before coding.
2. Follow the development phases in order.
3. Start with Phase 0 only.
4. Inspect the existing workspace.
5. Never overwrite existing user files without asking.
6. Do not install system software without approval.
7. Do not download AI models without approval.
8. Explain package installations before performing them.
9. Use Windows PowerShell commands.
10. Do not use Linux-only commands.
11. Do not invent installed software.
12. Do not invent API keys.
13. Do not claim features are working without testing.
14. Keep the application modular.
15. Write clean, maintainable code.
16. Add comments where necessary.
17. Use proper error handling.
18. Test each phase before continuing.
19. Update BUILD_PROGRESS.md.
20. Report changed files and test results.
21. Wait for approval before starting the next phase.

If any implementation is too heavy for this laptop, explain the limitation and suggest a lightweight alternative.

Do not silently change the requested design or technology stack.

---

21. FIRST PROMPT FOR COPILOT

After attaching this file to GitHub Copilot Agent, paste the following:

READ COPILOT_MASTER_INSTRUCTIONS.md COMPLETELY.

We are building the complete AI Interview Platform described in this document.

START WITH PHASE 0 ONLY.

My laptop:

- Windows 11.
- 8 GB RAM.
- Intel Iris Xe integrated graphics.
- Ollama already installed.

Your tasks:

1. Inspect my current workspace.
2. Check Python version.
3. Check Node.js version.
4. Check npm version.
5. Check Git.
6. Check Ollama version.
7. Run ollama list.
8. Check available disk space.
9. Check available RAM.
10. Identify missing software.

Create:

docs/ENVIRONMENT_REPORT.md

docs/BUILD_PROGRESS.md

IMPORTANT:

- Do not install anything yet.
- Do not download any AI models.
- Do not install CUDA.
- Do not create the complete application yet.
- Do not overwrite existing files.
- Use safe inspection commands only.
- Explain what is already installed.
- Explain what is missing.
- Recommend the next steps for my 8 GB RAM laptop.

STOP after Phase 0.

WAIT FOR MY APPROVAL BEFORE STARTING PHASE 1.

---

FINAL PROJECT GOAL

Build a complete, professional, functional AI Interview Platform with:

- Resume parsing.
- Role-based interview generation.
- Text interview.
- Voice/video interview.
- Professional female 2D avatar.
- Audio-driven lip-sync.
- Speech-to-text.
- Text-to-speech.
- LLM integration.
- RAG.
- AI evaluation.
- Resume improvement suggestions.
- Performance reports.
- PDF export.
- Interview history.
- Responsive professional UI.

The project must run locally on my Windows 11 laptop as much as possible without paid services or additional GPU hardware.

Build carefully, test every phase, and explain the implementation so that I understand the AI engineering concepts and can confidently present this project in my portfolio.


