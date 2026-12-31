# Environment audit

Checked on 2026-12-25 in the supplied Windows workspace.

| Tool | Status |
|---|---|
| Windows | Windows 11 Home Single Language, build family 10.0.26300 |
| Python 3.11 | Missing during audit; Python 3.11.9 installed via winget for the PRD |
| Python 3.12 | Present |
| Python 3.13 | Present |
| Node.js | Present, v18.20.8; supported by the selected Vite 6 and React Router 5 versions |
| npm | Present, 10.8.2 |
| Git | Present, 2.54.0.windows.1 |
| Ollama | Present, 0.40.25 |
| Ollama models | llama3.2:1b (1.3 GB), deepseek-r1:1.5b (1.1 GB), mistral:latest (4.4 GB) |
| VS Code CLI | Present, 1.151.1 |
| Python VS Code extensions | Python, Pylance, debugpy, Python Environments present |
| C: free space | About 242.9 GB |
| RAM | About 7.7 GiB visible; about 0.5 GiB free at audit time |

No model was downloaded. The machine is memory constrained at the observed time; the project starts with a deterministic mock evaluator and does not load an LLM or speech model in the background. Ollama can be configured later after a measured local test.

Python 3.11.9 was installed because it is explicitly required by the PRD. A Node 26 LTS upgrade was attempted but the Windows installer required an elevated UAC approval that did not complete; the selected Vite/Router stack remains compatible with the installed Node 18.20.8. No other global tools are required for the implemented baseline. No CUDA, Docker, WSL, or GPU software was installed.
