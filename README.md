# STRATA AI

STRATA AI is a Groq-powered multi-agent app for analyzing documents, screening resumes, and generating code and games. It serves the frontend and API from one FastAPI process.

## Requirements

- Python 3.11 or newer
- A Groq API key

## Setup (Windows PowerShell)

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
Copy-Item backend/.env.example backend/.env
```

Add your key to `backend/.env` as `GROQ_API_KEY=...`. Keep this file private; it is excluded from Git.

Start the app:

```powershell
python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8002
```

Open http://127.0.0.1:8002.

## Use

- Enter a task and attach PDF, DOCX, TXT, or Markdown documents with the **+** button.
- Results appear in a popup. General analysis results can be downloaded as PDF.
- Game-development requests produce a self-contained HTML game with a **Download Game** action.
- Resume screening accepts a job description in the prompt or as an attachment, plus resume files.

The provider model is configured by `LLM_MODEL` in `backend/.env`. The example uses `openai/gpt-oss-120b`.
