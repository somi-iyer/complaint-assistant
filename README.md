# Consumer Complaint Assistant (India, e-commerce)

A staged demo of an LLM agent with tools and memory, evaluated with Promptfoo.

| Stage | Behavior | Expected evals |
|---|---|---|
| v0 | Calls the LLM, returns the answer | Run, fail by design |
| v1 | Classifies the problem, looks up consumer rights | Accuracy, tool usage, hallucination pass |
| v2 | Recommends and helps with next steps, with memory | All five dimensions (accuracy, tool usage, hallucination, completeness, tone) pass thresholds on the dev cases |

The locked test cases were written by the same AI assistant that tunes the agent, so they are a weaker check than cases written by someone else.

## Setup (Windows)
1. Install Node.js LTS and Python 3.10+.
2. Create the project in a short path outside OneDrive, e.g. `C:\dev\complaint-assistant`.
3. `py -m venv .venv` then activate it (`.venv\Scripts\activate.bat` in cmd).
4. `pip install -r requirements.txt`
5. Copy `.env.example` to `.env` and add free-tier keys.
6. Open Claude Code in this folder and run `/next-step`.

Read `CLAUDE.md` first, then `docs/progress.md`.
How we test the assistant, with results and commands: [docs/evals-guide.md](docs/evals-guide.md).
