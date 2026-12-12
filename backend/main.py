"""STRATA AI - resume screening multi-agent backend.
Agents: CORE -> PARSER -> GAPS -> MATCHER -> RANKER -> REPORTER. Supports re-ranking.
Every status event sent to the UI is emitted by real pipeline code.
"""
import os, io, re, json, uuid, time, asyncio, sqlite3
from pathlib import Path
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, Form, Body
from fastapi.responses import StreamingResponse, JSONResponse, FileResponse, Response
from fastapi.staticfiles import StaticFiles

load_dotenv()
KEY = os.getenv("GROQ_API_KEY", "")
MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
TIMEOUT = float(os.getenv("LLM_TIMEOUT", "90"))
DB = os.getenv("DB_PATH", "strata.db")
MIN_RESUMES = 15
FIELDS = ["name", "email", "phone", "location", "summary", "skills", "experience",
          "education", "certifications", "links"]
JOBS: dict = {}

db = sqlite3.connect(DB, check_same_thread=False)
db.execute("create table if not exists runs(id text primary key, ts real, mode text, result text)")

app = FastAPI(title="STRATA AI")

## ---------- LLM provider layer (Groq API) ----------
def shrink_user_context(user: str) -> str:
    marker = "\n[Middle of context omitted after Groq rejected the request size.]\n"
    keep = len(user) // 2
    if keep <= len(marker) + 1024:
        raise RuntimeError("Groq rejected a small request as too large. Try a shorter prompt or fewer documents.")
    keep -= len(marker)
    head = keep * 3 // 4
    tail = keep - head
    return user[:head] + marker + user[-tail:]

async def llm(system: str, user: str, mt: int = 1500) -> str:
    async with httpx.AsyncClient(timeout=TIMEOUT) as c:
        for attempt in range(3):
            try:
                r = await c.post("https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {KEY}"},
                    json={
                        "model": MODEL,
                        "max_tokens": mt,
                        "messages": [
                            {"role": "system", "content": system},
                            {"role": "user", "content": user}
                        ]
                    })
                if r.status_code in (429, 500, 529):
                    await asyncio.sleep(2 ** attempt); continue
                if r.status_code == 413:
                    if attempt == 2:
                        raise RuntimeError("Groq still rejected the request after reducing its context. Try fewer documents or a shorter task.")
                    user = shrink_user_context(user)
                    continue
                r.raise_for_status()
                return r.json()["choices"][0]["message"]["content"]
            except httpx.TimeoutException:
                if attempt == 2: raise RuntimeError("LLM request timed out")
        raise RuntimeError("LLM unavailable after retries")

async def llm_json(system: str, user: str, mt: int = 1500) -> dict:
    system += "\nReply with ONLY one valid JSON object. No markdown, no commentary."
    for _ in range(2):
        t = re.sub(r"^```(json)?|```$", "", (await llm(system, user, mt)).strip()).strip()
        try: return json.loads(t)
        except json.JSONDecodeError: user += "\n(Previous reply was not valid JSON. Return JSON only.)"
    raise RuntimeError("Agent returned invalid JSON")

# ---------- Agent system prompts ----------
PARSER_SYS = ("You are the PARSER AGENT. Extract from the resume text a JSON object with keys: "
  "name, email, phone, location, summary (string), skills (list), experience (list of "
  '{"title","company","years"}), total_years (number), education (list), certifications (list), '
  "links (list). Use null or [] for anything NOT present in the resume. Never invent data.")
MATCH_SYS = ("You are the MATCHING AGENT. Given a job description and one parsed candidate, return JSON: "
  '{"score": 0-100 integer, "matched_skills": [str], "missing_skills": [str required by the job but absent], '
  '"relevance": "high|medium|low|none", "relevant_years": number, "notes": one sentence}. '
  "Score by required-skill coverage, relevance of past experience to THIS role, and seniority fit. A candidate whose "
  "experience is in an unrelated field must get relevance low or none and a low score, however many years they have. "
  "Never invent skills. Do not penalise missing contact details.")
RANK_SYS = ("You are the RANKING AGENT. You get a job description and all candidates with match scores. Return JSON: "
  '{"order": [every file name exactly once, best to worst], "summary": "3-4 sentence executive summary of the pool", '
  '"flags": [str]}. Use score as the base; reorder only for a clear reason (ties, score contradicting notes) and say why in flags.')
REPORT_SYS = ("You are the REPORT AGENT. Write an evaluation report for ONE candidate against the job, using only the data given. "
  'Return JSON: {"overview": str, "strengths": [str], "gaps": [str], "missing_information": [str], '
  '"recommendation": "Shortlist|Consider|Reject", "reasoning": str}.')

# ---------- Demo mode (heuristic, NO LLM - clearly labelled in the UI) ----------
SKILL_WORDS = "python java javascript typescript react node sql aws docker kubernetes excel tableau machine learning django fastapi c++ go rust html css git linux".split()
def demo_parse(t: str) -> dict:
    low = t.lower()
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", t); phone = re.search(r"\+?\d[\d\s().-]{8,}\d", t)
    yrs = [int(x) for x in re.findall(r"(\d+)\+?\s*years", low)]
    return {"name": t.strip().splitlines()[0][:60] if t.strip() else None,
        "email": email.group() if email else None, "phone": phone.group().strip() if phone else None,
        "location": None, "summary": "present" if re.search(r"summary|objective|profile", low) else None,
        "skills": [s for s in SKILL_WORDS if s in low], "experience": ["x"] if "experience" in low else [],
        "total_years": max(yrs) if yrs else 0,
        "education": ["x"] if re.search(r"education|b\.?tech|bachelor|master|degree", low) else [],
        "certifications": ["x"] if "certif" in low else [],
        "links": re.findall(r"(?:linkedin|github)\.com/\S+", low)}
def demo_match(d: dict, jd: str) -> dict:
    want = {w for w in re.findall(r"[a-z+#]{2,}", jd.lower()) if w in SKILL_WORDS}
    have = set(d.get("skills", [])); hit = want & have; cov = len(hit) / len(want) if want else 0
    return {"score": min(100, int(cov * 70 + min(d.get("total_years") or 0, 10) * 3)), "matched_skills": sorted(hit),
            "missing_skills": sorted(want - have), "relevance": "high" if cov >= .6 else "medium" if cov >= .3 else "low" if hit else "none",
            "relevant_years": d.get("total_years") or 0, "notes": "DEMO keyword match, not an AI assessment."}
def demo_report(f: dict) -> dict:
    m = f["match"]; sc = m["score"]
    return {"overview": "DEMO report (keyword based).", "strengths": m["matched_skills"], "gaps": m["missing_skills"],
            "missing_information": f["missing"], "recommendation": "Shortlist" if sc >= 70 else "Consider" if sc >= 40 else "Reject",
            "reasoning": "Based on keyword coverage only."}

# ---------- File extraction ----------
def extract(name: str, data: bytes) -> str:
    ext = Path(name).suffix.lower()
    if ext == ".pdf":
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages)
    if ext == ".docx":
        import docx
        return "\n".join(p.text for p in docx.Document(io.BytesIO(data)).paragraphs)
    return data.decode("utf-8", errors="ignore")

# ---------- Orchestrator ----------
def emit(job, agent, status, msg, data=None, type="event"):
    job["events"].append({"type": type, "agent": agent, "status": status, "msg": msg,
                          "data": data or {}, "ts": time.time()})

async def parse_stage(job):
    files, demo = job["files"], job["demo"]; n = len(files); sem = asyncio.Semaphore(4)
    E = lambda *a, **k: emit(job, *a, **k)
    E("core", "working", f"Received {n} resumes. Plan: parse -> gap check -> match -> rank -> report.")
    E("parser", "working", "Extracting structured data from resumes", {"done": 0, "total": n}); done = 0
    async def parse(f):
        nonlocal done
        async with sem:
            if "parsed" in f:
                done += 1; E("parser", "working", f"Reused {f['name']}", {"done": done, "total": n}); return
            try: f["parsed"] = demo_parse(f["text"]) if demo else await llm_json(PARSER_SYS, f["text"][:12000])
            except Exception as e: f["parsed"], f["error"] = {}, str(e)
            done += 1
            E("parser", "working", f"Parsed {f['name']}" + (" (failed)" if f.get("error") else ""), {"done": done, "total": n})
    await asyncio.gather(*[parse(f) for f in files])
    E("parser", "completed", f"{sum(1 for f in files if not f.get('error'))}/{n} resumes parsed", {"done": n, "total": n})
    E("gaps", "working", "Checking for missing information", {"done": 0, "total": n})
    for i, f in enumerate(files, 1):
        f["missing"] = FIELDS[:] if f.get("error") else [k for k in FIELDS if not f["parsed"].get(k)]
        E("gaps", "working", f"{f['name']}: {len(f['missing'])} missing", {"done": i, "total": n}); await asyncio.sleep(0.05)
    E("gaps", "completed", f"{sum(1 for f in files if f['missing'])} resumes have missing information", {"done": n, "total": n})

async def evaluate(job, jd):
    files, demo = job["files"], job["demo"]; n = len(files); sem = asyncio.Semaphore(4)
    E = lambda *a, **k: emit(job, *a, **k)
    job["version"] = job.get("version", 0) + 1
    E("core", "working", f"Evaluating against the job description (ranking v{job['version']})")
    E("matcher", "working", "Matching skills to job requirements", {"done": 0, "total": n}); done = 0
    async def match(f):
        nonlocal done
        async with sem:
            try:
                if f.get("error"): raise RuntimeError(f["error"])
                f["match"] = demo_match(f["parsed"], jd) if demo else await llm_json(
                    MATCH_SYS, f"JOB DESCRIPTION:\n{jd}\n\nCANDIDATE:\n{json.dumps(f['parsed'])}")
            except Exception as e:
                f["match"] = {"score": 0, "matched_skills": [], "missing_skills": [], "relevance": "none", "relevant_years": 0, "notes": f"Could not evaluate: {e}"}
            done += 1; E("matcher", "working", f"{f['name']}: {f['match'].get('score', 0)}", {"done": done, "total": n})
    await asyncio.gather(*[match(f) for f in files])
    E("matcher", "completed", "Skill matching complete", {"done": n, "total": n})
    # RANKER
    E("ranker", "working", "Ranking candidates")
    by = {f["name"]: f for f in files}; order = sorted(by, key=lambda k: -by[k]["match"].get("score", 0)); summary, flags, ok = "", [], True
    if demo: summary = "DEMO MODE: heuristic keyword ranking only. Add an API key for AI evaluation."
    else:
        try:
            table = [{"file": k, "score": f["match"].get("score"), "relevance": f["match"].get("relevance"), "matched": f["match"].get("matched_skills"),
                      "missing": f["match"].get("missing_skills"), "notes": f["match"].get("notes")} for k, f in by.items()]
            r = await llm_json(RANK_SYS, f"JOB DESCRIPTION:\n{jd}\n\nCANDIDATES:\n{json.dumps(table)}")
            if sorted(r.get("order", [])) == sorted(by): order = r["order"]
            else: flags.append("Ranker returned an incomplete order; score order used.")
            summary = r.get("summary", ""); flags += r.get("flags", [])
        except Exception as e:
            ok = False; E("ranker", "failed", f"Ranking failed: {e}"); flags.append("Ranking agent failed; score order used.")
    ranked = [by[k] for k in order]
    if ok: E("ranker", "completed", f"Ranked {n} candidates")
    # REPORTER
    E("reporter", "working", "Writing evaluation reports", {"done": 0, "total": n}); done = 0
    async def rep(f):
        nonlocal done
        async with sem:
            try:
                f["report"] = demo_report(f) if demo else await llm_json(REPORT_SYS, json.dumps(
                    {"job_description": jd, "candidate": f["parsed"], "evaluation": f["match"], "missing_info_fields": f["missing"]}))
            except Exception as e:
                f["report"] = {"overview": f"Report failed: {e}", "strengths": [], "gaps": [], "missing_information": f["missing"], "recommendation": "Consider", "reasoning": ""}
            done += 1; E("reporter", "working", f"Report written: {f['name']}", {"done": done, "total": n})
    await asyncio.gather(*[rep(f) for f in ranked])
    E("reporter", "completed", "All reports written", {"done": n, "total": n})
    cands = [{"rank": i + 1, "file": f["name"], "name": f["parsed"].get("name") or f["name"], "email": f["parsed"].get("email"),
              "score": f["match"].get("score", 0), "relevance": f["match"].get("relevance", "none"),
              "matched_skills": f["match"].get("matched_skills", []), "missing_skills": f["match"].get("missing_skills", []),
              "notes": f["match"].get("notes", ""), "missing": f["missing"], "report": f["report"]} for i, f in enumerate(ranked)]
    return {"mode": "demo" if demo else "ai", "version": job["version"], "total": n, "summary": summary, "flags": flags, "candidates": cands,
            "missing_report": [{"file": c["file"], "name": c["name"], "missing": c["missing"]} for c in cands if c["missing"]]}

AGENTS = {
 "reader": "You are the READER AGENT. Read the attached documents and extract or summarise exactly what the subtask needs. Use only what the documents say.",
 "analyst": "You are the ANALYST AGENT. Analyse the information given, find patterns, reason carefully and give recommendations. State assumptions.",
 "planner": "You are the PLANNING AGENT. Break the goal into ordered, actionable steps with dependencies.",
 "writer": "You are the WRITER AGENT. Produce clear, well-structured written or creative content for the subtask.",
 "coder": "You are the CODING AGENT. Produce correct, complete code or a technical explanation for the subtask. For game-development requests, deliver a complete runnable game implementation, not only a design or pseudocode. Include the chosen platform, all source code, controls, win/draw handling where relevant, and exact run instructions. If the user did not choose a platform, prefer a self-contained HTML/CSS/JavaScript game that can run in a browser. Put the complete HTML document in one fenced html code block."}
ROUTE_SYS = ("You are STRATA CORE, the orchestrator. Decide how to handle the request. Return JSON: "
 '{"intent": "resume_screening" or "general", "title": "max 6 words", "job_description": "full job description if the request contains one, else empty", '
 '"jd_file": "name of the attached file that is the job description, else empty", "subtasks": [{"agent": "reader|analyst|planner|writer|coder", "task": "specific instruction"}]}. '
 "Use resume_screening ONLY when asked to screen, rank or evaluate candidates/resumes against a job. For general tasks give 1-4 subtasks in execution order, "
 "using only the agents needed (summarise a PDF -> reader; analyse a contract -> reader, analyst; plan from a document -> reader, planner).")
VERIFY_SYS = ("You are the VERIFICATION AGENT. Check the agent outputs against the user request and the documents. Return JSON: "
 '{"approved": bool, "issues": [str: factual errors, claims not supported by the documents, missing parts], "corrections": str}.')
COMPOSE_SYS = ("You are STRATA CORE. Combine the agent outputs into the final answer, applying the verifier's corrections. Return JSON: "
 '{"summary": "3-5 sentence executive summary", "detail": "the full detailed output as plain text", "findings": [str], "recommendations": [str], "sources": [attached file names actually used]}.')

GAME_REQUEST = re.compile(r"\b(?:build|create|develop|make|implement|code|program)\b.{0,80}\b(?:game|tic[- ]?tac[- ]?toe|chess|checkers|sudoku)\b|\b(?:game|tic[- ]?tac[- ]?toe|chess|checkers|sudoku)\b.{0,80}\b(?:build|create|develop|make|implement|code|program)\b", re.I)

def compact_agent_outputs(outputs: list[dict], limit: int = 16000) -> list[dict]:
    compact = []
    remaining = limit
    for index, item in enumerate(outputs):
        allowance = max(512, remaining // (len(outputs) - index))
        output = item["output"]
        marker = "\n[Agent output shortened for downstream context.]\n"
        if len(output) > allowance:
            content_limit = allowance - len(marker)
            head = content_limit * 3 // 4
            output = output[:head] + marker + output[-(content_limit - head):]
        compact.append({"agent": item["agent"], "task": item["task"][:1000], "output": output})
        remaining -= len(output)
    return compact

async def general_task(job, prompt, route):
    E = lambda *a, **k: emit(job, *a, **k)
    if job["demo"]: raise RuntimeError("Demo mode only supports resume ranking. Turn it off and add an API key for other tasks.")
    is_game = bool(GAME_REQUEST.search(prompt))
    subs = [x for x in route.get("subtasks", []) if x.get("agent") in AGENTS][:4] or [{"agent": "reader" if job["docs"] else "writer", "task": prompt}]
    if is_game:
        coder = next((x for x in subs if x["agent"] == "coder"), None)
        subs = [coder or {"agent": "coder", "task": f"Build the complete, runnable game requested here. Request: {prompt}"}]
    plan = ["coder"] if is_game else list(dict.fromkeys([x["agent"] for x in subs] + ["verifier"]))
    E("core", "working", "Workflow: " + " -> ".join(plan), {"plan": plan}, type="plan")
    ctx = "\n\n".join(f"### {f['name']}\n{f['text'][:15000]}" for f in job["docs"])[:80000] or "(no documents attached)"
    outs = []
    for x in subs:
        a = x["agent"]; E(a, "working", x["task"][:120], {"done": 0, "total": 1})
        try:
            t = await llm(AGENTS[a], f"USER REQUEST:\n{prompt}\n\nDOCUMENTS:\n{ctx}\n\nPRIOR AGENT OUTPUTS:\n{json.dumps(outs)[:20000]}\n\nYOUR SUBTASK:\n{x['task']}", 3000)
        except Exception as e:
            E(a, "failed", str(e)); raise RuntimeError(f"{a} agent failed: {e}")
        outs.append({"agent": a, "task": x["task"], "output": t}); E(a, "completed", "Done", {"done": 1, "total": 1})
    compact_outputs = compact_agent_outputs(outs)
    if is_game:
        ver = {"issues": [], "corrections": ""}
    else:
        E("verifier", "working", "Checking outputs against the request and documents")
        try:
            verify_context = {"request": prompt[:4000], "documents": ctx[:12000], "outputs": compact_outputs}
            ver = await llm_json(VERIFY_SYS, json.dumps(verify_context), 1200)
            E("verifier", "completed", f"{len(ver.get('issues', []))} issues found")
        except Exception as e:
            ver = {"issues": ["Verification failed; output is unchecked."], "corrections": ""}; E("verifier", "failed", str(e))
    E("core", "working", "Combining agent outputs into the final result")
    if is_game:
        coder_output = next(x["output"] for x in outs if x["agent"] == "coder")
        fin = {"summary": "A complete, runnable game implementation is included below.",
               "detail": coder_output, "findings": [], "recommendations": [],
               "sources": [f["name"] for f in job["docs"]]}
    else:
        try:
            compose_context = {"request": prompt[:4000], "outputs": compact_outputs,
                              "verification": {"issues": ver.get("issues", [])[:20],
                                               "corrections": str(ver.get("corrections", ""))[:3000]}}
            fin = await llm_json(COMPOSE_SYS, json.dumps(compose_context), 2500)
        except Exception as e:
            details = "\n\n".join(f"{x['agent'].upper()}\n{x['output']}" for x in outs)
            ver.setdefault("issues", []).append(f"Final synthesis unavailable; agent outputs are shown directly: {e}")
            fin = {"summary": "The agents completed their work. Their outputs are shown below.",
                   "detail": details, "findings": [], "recommendations": [],
                   "sources": [f["name"] for f in job["docs"]]}
    return {"kind": "general", "game": is_game, "title": route.get("title") or prompt[:40], "prompt": prompt, "summary": fin.get("summary", ""),
            "detail": fin.get("detail", ""), "findings": fin.get("findings", []), "recommendations": fin.get("recommendations", []),
            "sources": fin.get("sources", []), "issues": ver.get("issues", []), "contributions": outs}

async def run_task(jid, prompt):
    job = JOBS[jid]; docs = job["docs"]; E = lambda *a, **k: emit(job, *a, **k)
    try:
        E("core", "working", "Understanding your request...")
        if job["demo"]:
            route = {"intent": "resume_screening" if re.search(r"rank|resume|screen|candidate|\bcv", prompt.lower()) else "general", "title": "Resume screening", "job_description": prompt}
        else:
            route = await llm_json(ROUTE_SYS, json.dumps({"request": prompt, "files": [{"name": f["name"], "preview": f["text"][:400]} for f in docs]}))
            if route.get("intent") == "general" and GAME_REQUEST.search(prompt):
                subtasks = route.get("subtasks", [])
                coder = next((x for x in subtasks if x.get("agent") == "coder"), None)
                if coder:
                    coder["task"] = f"Build the complete, runnable game requested here. Provide all source code and exact run instructions. Request: {prompt}"
                else:
                    coder = {"agent": "coder", "task": f"Build the complete, runnable game requested here. Provide all source code and exact run instructions. Request: {prompt}"}
                route["subtasks"] = [x for x in subtasks if x.get("agent") != "coder"][:3] + [coder]
        if route.get("intent") == "resume_screening":
            jdf = next((f for f in docs if f["name"] == route.get("jd_file")), None)
            jd = jdf["text"][:8000] if jdf else (route.get("job_description") or "").strip()
            if not jd: raise RuntimeError("To rank candidates, put the job description in your message or attach it as a file.")
            job["files"] = [f for f in docs if f is not jdf]
            if not job["files"]: raise RuntimeError("Attach the resumes to screen (use the + button).")
            plan = ["gaps", "matcher", "ranker", "reporter"] if all("parsed" in f for f in job["files"]) else ["parser", "gaps", "matcher", "ranker", "reporter"]
            E("core", "working", f"Workflow: resume screening of {len(job['files'])} resumes", {"plan": plan}, type="plan")
            await parse_stage(job); result = await evaluate(job, jd)
            result.update(kind="screening", title=route.get("title") or "Resume screening", prompt=prompt)
            if result["total"] < MIN_RESUMES: result["flags"].insert(0, f"Only {result['total']} resumes were attached; {MIN_RESUMES} or more is recommended.")
        else:
            result = await general_task(job, prompt, route)
        db.execute("insert or replace into runs values(?,?,?,?)", (f"{jid}-{int(time.time())}", time.time(), result.get("mode", "ai"), json.dumps(result))); db.commit()
        emit(job, "core", "completed", "Task complete", {"result": result}, type="done")
    except Exception as e:
        emit(job, "core", "failed", f"{e}", type="error")

# ---------- API ----------
@app.get("/api/status")
def status(): return {"ai_configured": bool(KEY), "model": MODEL, "min_resumes": MIN_RESUMES}

@app.post("/api/export/pdf")
def export_pdf(result: dict = Body(...)):
    from io import BytesIO
    from xml.sax.saxutils import escape
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

    buffer = BytesIO()
    styles = getSampleStyleSheet()
    title_style = styles["Title"]
    heading_style = styles["Heading2"]
    body_style = ParagraphStyle("ReportBody", parent=styles["BodyText"], leading=15, spaceAfter=8)
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=20 * mm, leftMargin=20 * mm,
                            topMargin=18 * mm, bottomMargin=18 * mm, title=str(result.get("title", "STRATA AI Result")))
    story = [Paragraph(escape(str(result.get("title", "STRATA AI Result"))), title_style), Spacer(1, 8)]

    def add_section(title, value):
        if value:
            text = escape(str(value)).replace("\n", "<br/>")
            story.extend([Paragraph(escape(title), heading_style), Paragraph(text, body_style)])

    add_section("Executive summary", result.get("summary"))
    add_section("Detailed output", result.get("detail"))
    for key, title in (("findings", "Key findings"), ("recommendations", "Recommendations"),
                       ("issues", "Verifier notes"), ("sources", "Sources")):
        values = result.get(key) or []
        if values:
            story.append(Paragraph(escape(title), heading_style))
            story.extend(Paragraph("&#8226; " + escape(str(item)), body_style) for item in values)
    doc.build(story)
    return Response(buffer.getvalue(), media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="strata-analysis.pdf"'})

@app.post("/api/task")
async def task(prompt: str = Form(""), files: list[UploadFile] = File(default=[]), job_id: str = Form("")):
    if not KEY:
        return JSONResponse({"error": "GROQ_API_KEY is not set in backend/.env. Add it to enable AI."}, 400)
    if not prompt.strip(): return JSONResponse({"error": "Describe the task first."}, 400)
    new = []
    for f in files:
        text = extract(f.filename, await f.read())
        new.append({"name": f.filename, "text": text if text.strip() else "(no extractable text)"})
    job = JOBS.get(job_id)
    if job: job["docs"] += new; job["events"] = []; job["demo"] = False
    else: job_id = uuid.uuid4().hex[:10]; job = JOBS[job_id] = {"events": [], "docs": new, "demo": False}
    asyncio.create_task(run_task(job_id, prompt))
    return {"job_id": job_id, "files": [f["name"] for f in job["docs"]]}

@app.get("/api/events/{jid}")
async def events(jid: str):
    async def gen():
        i = 0
        while jid in JOBS:
            ev = JOBS[jid]["events"]
            while i < len(ev):
                yield f"data: {json.dumps(ev[i])}\n\n"
                if ev[i]["type"] in ("done", "error"): return
                i += 1
            await asyncio.sleep(0.2)
    return StreamingResponse(gen(), media_type="text/event-stream")

@app.get("/api/history")
def history():
    return [{"id": r[0], "ts": r[1], "mode": r[2], "title": r[3], "kind": r[4]} for r in db.execute(
        "select id,ts,mode,json_extract(result,'$.title'),json_extract(result,'$.kind') from runs order by ts desc limit 40")]

@app.get("/api/history/{rid}")
def hist_one(rid: str):
    r = db.execute("select result from runs where id=?", (rid,)).fetchone()
    return json.loads(r[0]) if r else JSONResponse({"error": "not found"}, 404)

FE = Path(__file__).parent.parent / "frontend"
app.mount("/assets", StaticFiles(directory=FE / "assets"), name="assets")
@app.get("/")
def index(): return FileResponse(FE / "index.html")
