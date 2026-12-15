# STRATA AI

## Run

```powershell
.venv\Scripts\python.exe build_preview.py
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/

## Groq API key

Paste your key into `groq_api_key.txt`. The file is excluded by `.gitignore` and should never be committed.

Example tasks:

- `Build a simple calculator`
- Ask STRATA a general question or request a text/code task
