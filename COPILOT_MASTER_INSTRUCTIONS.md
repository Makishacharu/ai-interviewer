# AI Interview Platform build notes

Use `PRD.md` as the product specification. Implement and verify the end-to-end local practice flow before adding optional heavyweight AI packages.

- Use local SQLite and a mock evaluator by default.
- Never download models without candidate approval.
- Never invent candidate details or resume achievements.
- Keep uploaded resumes private and enforce account ownership at each endpoint.
- Video, microphone, and speech recognition require explicit browser permission; never store raw recordings by default.
- Evaluate answer text only, not appearance or voice traits.
- Keep the app usable without Ollama or speech-recognition support.
