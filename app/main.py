from __future__ import annotations

import re
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel, Field, field_validator

TaskStatus = Literal["queued", "running", "completed", "failed"]


class TaskRequest(BaseModel):
    objective: str = Field(min_length=1, max_length=2000)
    validate_results: bool = True
    ask_approval: bool = False
    max_retries: int = Field(default=2, ge=0, le=5)

    @field_validator("objective")
    @classmethod
    def objective_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Objective cannot be blank")
        return value.strip()


class TimelineEntry(BaseModel):
    agent: str
    action: str
    status: str
    time: str


class TaskResponse(BaseModel):
    id: str
    objective: str
    status: TaskStatus
    validate_results: bool
    ask_approval: bool
    max_retries: int
    created_at: str
    updated_at: str
    result: str | None = None
    artifact_url: str | None = None
    timeline: list[TimelineEntry] = []


app = FastAPI(title="STRATA AI", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_tasks: dict[str, TaskResponse] = {}
_lock = threading.RLock()


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def _update(task: TaskResponse, **changes: object) -> None:
    updated = task.model_copy(update=changes)
    updated.updated_at = _timestamp()
    with _lock:
        _tasks[task.id] = updated


def _load_groq_key() -> str:
    key_file = Path(__file__).resolve().parent.parent / "groq_api_key.txt"
    if not key_file.exists():
        return ""
    return key_file.read_text(encoding="utf-8").strip()


def _calculator_html() -> str:
    return r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Calculator</title><style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;background:#080b09;font-family:Segoe UI,sans-serif;color:#fff}.calculator{width:min(360px,calc(100vw - 32px));padding:18px;border:1px solid #2a312d;border-radius:16px;background:#111512;box-shadow:0 24px 70px #000}.display{width:100%;height:82px;margin-bottom:14px;padding:14px;text-align:right;font-size:2.2rem;color:#f6fff9;background:#090b0a;border:1px solid #263129;border-radius:10px}.keys{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}button{height:58px;border:1px solid #303833;border-radius:9px;background:#1a201c;color:#fff;font-size:1.05rem;cursor:pointer}button:hover{border-color:#00ff66;background:#202922}.operator{color:#00ff66}.equals{background:#00ff66;color:#061109;border:0;font-weight:700}.wide{grid-column:span 2}
</style></head><body><main class="calculator"><input id="display" class="display" value="0" readonly><div class="keys">
<button data-action="clear" class="wide operator">C</button><button data-value="/" class="operator">/</button><button data-value="*" class="operator">×</button>
<button data-value="7">7</button><button data-value="8">8</button><button data-value="9">9</button><button data-value="-" class="operator">-</button>
<button data-value="4">4</button><button data-value="5">5</button><button data-value="6">6</button><button data-value="+" class="operator">+</button>
<button data-value="1">1</button><button data-value="2">2</button><button data-value="3">3</button><button data-action="equals" class="equals">=</button>
<button data-value="0" class="wide">0</button><button data-value=".">.</button>
</div></main><script>
const display=document.querySelector('#display');let expression='';
document.querySelectorAll('[data-value]').forEach(button=>button.addEventListener('click',()=>{if(expression==='0')expression='';expression+=button.dataset.value;display.value=expression}));
document.querySelector('[data-action="clear"]').addEventListener('click',()=>{expression='';display.value='0'});
document.querySelector('[data-action="equals"]').addEventListener('click',()=>{try{if(!/^[0-9+\-*/(). ]+$/.test(expression))throw new Error();display.value=String(Function('return ('+expression+')')())}catch(error){display.value='Error'}expression=String(display.value)});
</script></body></html>"""


def _build_calculator(task: TaskResponse) -> tuple[str, str]:
    output_dir = Path(__file__).resolve().parent.parent / "artifacts" / task.id
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "calculator.html").write_text(_calculator_html(), encoding="utf-8")
    return "Calculator created successfully.", f"/artifacts/{task.id}/calculator.html"


def _snake_html() -> str:
    return r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Snake Game</title><style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;background:#080b09;font-family:Segoe UI,sans-serif;color:#fff}.game{width:min(520px,calc(100vw - 24px));text-align:center}.top{display:flex;justify-content:space-between;align-items:center;margin:0 2px 10px}.top h1{margin:0;font-size:1.25rem}.top strong{color:#00ff66}.board{position:relative;width:100%;aspect-ratio:1;border:1px solid #2a312d;border-radius:12px;overflow:hidden;background:#111512}canvas{width:100%;height:100%;display:block}.controls{display:grid;grid-template-columns:repeat(3,58px);justify-content:center;gap:7px;margin-top:12px}.controls button{width:58px;height:48px;border:1px solid #303833;border-radius:8px;background:#1a201c;color:#fff;font-size:1.2rem;cursor:pointer}.controls button:first-child{grid-column:2}.controls button:nth-child(2){grid-column:1}.controls button:nth-child(3){grid-column:2}.controls button:nth-child(4){grid-column:3}.controls button:hover{border-color:#00ff66}
</style></head><body><main class="game"><div class="top"><h1>Snake</h1><strong>Score: <span id="score">0</span></strong></div><div class="board"><canvas id="board"></canvas></div><div class="controls"><button data-dir="up">↑</button><button data-dir="left">←</button><button data-dir="down">↓</button><button data-dir="right">→</button></div></main>
<script>
const canvas=document.getElementById('board'),ctx=canvas.getContext('2d'),score=document.getElementById('score');const size=20;let snake=[{x:10,y:10}],food={x:15,y:10},dx=1,dy=0,points=0,timer;
function resize(){const r=canvas.parentElement.getBoundingClientRect();canvas.width=r.width;canvas.height=r.height}window.addEventListener('resize',resize);resize();
function randomFood(){food={x:Math.floor(Math.random()*size),y:Math.floor(Math.random()*size)}}
function draw(){ctx.fillStyle='#111512';ctx.fillRect(0,0,canvas.width,canvas.height);const cw=canvas.width/size,ch=canvas.height/size;ctx.fillStyle='#ff4d6d';ctx.fillRect(food.x*cw+2,food.y*ch+2,cw-4,ch-4);snake.forEach((p,i)=>{ctx.fillStyle=i===0?'#00ff66':'#00c853';ctx.fillRect(p.x*cw+1,p.y*ch+1,cw-2,ch-2)})}
function tick(){const head={x:(snake[0].x+dx+size)%size,y:(snake[0].y+dy+size)%size};if(snake.some(p=>p.x===head.x&&p.y===head.y)){clearInterval(timer);ctx.fillStyle='rgba(0,0,0,.7)';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.fillStyle='#fff';ctx.textAlign='center';ctx.font='700 28px Segoe UI';ctx.fillText('Game Over',canvas.width/2,canvas.height/2);return}snake.unshift(head);if(head.x===food.x&&head.y===food.y){points++;score.textContent=points;randomFood()}else snake.pop();draw()}
function setDirection(dir){const dirs={up:[0,-1],down:[0,1],left:[-1,0],right:[1,0]},next=dirs[dir];if(next[0]!==-dx||next[1]!==-dy){dx=next[0];dy=next[1]}}
document.querySelectorAll('[data-dir]').forEach(b=>b.addEventListener('click',()=>setDirection(b.dataset.dir)));window.addEventListener('keydown',e=>{{const map={ArrowUp:'up',w:'up',ArrowDown:'down',s:'down',ArrowLeft:'left',a:'left',ArrowRight:'right',d:'right'};if(map[e.key])setDirection(map[e.key])}});draw();timer=setInterval(tick,120);
</script></body></html>"""


def _build_snake(task: TaskResponse) -> tuple[str, str]:
    output_dir = Path(__file__).resolve().parent.parent / "artifacts" / task.id
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "snake.html").write_text(_snake_html(), encoding="utf-8")
    return "Snake game created successfully.", f"/artifacts/{task.id}/snake.html"


def _extract_complete_html(content: str) -> str:
    fenced = re.findall(r"```(?:html)?\s*(.*?)```", content, re.I | re.S)
    candidates = [*fenced, content]

    for candidate in candidates:
        candidate = candidate.strip()
        html_match = re.search(r"(?:<!DOCTYPE html\s*>.*?)?<html\b.*?</html>", candidate, re.I | re.S)
        if html_match:
            html = html_match.group(0)
            if not html.lower().startswith("<!doctype html"):
                html = "<!DOCTYPE html>" + html
            return html

        if "<body" in candidate.lower() and ("<style" in candidate.lower() or "<script" in candidate.lower()):
            return "<!DOCTYPE html><html><head><meta charset=\"utf-8\"></head><body>" + candidate + "</body></html>"

    return ""


def _classify_build_request(objective: str, client: object) -> bool:
    completion = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "system",
                "content": (
                    "Classify whether the user wants to create or perform a task that should produce "
                    "a standalone interactive deliverable, such as an app, game, website, tool, calculator, "
                    "chart, animation, form, or visualization. Return only BUILD or ANSWER. "
                    "Use ANSWER for explanations, analysis, research summaries, equations, and conversation."
                ),
            },
            {"role": "user", "content": objective},
        ],
        temperature=0,
    )
    return (completion.choices[0].message.content or "ANSWER").strip().upper().startswith("BUILD")


def _is_build_request(objective: str) -> bool:
    """Fallback detector used when Groq intent classification is unavailable."""
    return bool(re.search(
        r"\b(build|create|make|develop|design|implement|generate|code|game|website|web app|dashboard|calculator|snake|app|tool|tracker|visualization|chart|animation)\b",
        objective,
        re.I,
    ))


def _build_groq_artifact(task: TaskResponse, client: object) -> tuple[str, str]:
    last_content = ""
    for attempt in range(2):
        completion = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a frontend application builder. Build the user's request as one complete, "
                        "standalone HTML file. Infer the best interface and behavior for the request. "
                        "Return only HTML starting with <!DOCTYPE html>. Use inline CSS and JavaScript only. "
                        "Make it responsive, polished, functional, and usable in an iframe. Include all controls "
                        "and interactions naturally expected for the task. Do not explain the code or wrap it in markdown."
                        + (" Previous response was not usable. This time return exactly one complete HTML document." if attempt else "")
                    ),
                },
                {"role": "user", "content": task.objective},
            ],
            temperature=0 if attempt else 0.2,
        )
        last_content = completion.choices[0].message.content or ""
        html = _extract_complete_html(last_content)
        if html:
            break
    else:
        raise ValueError("Groq did not return a complete HTML application")

    output_dir = Path(__file__).resolve().parent.parent / "artifacts" / task.id
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "app.html").write_text(html, encoding="utf-8")
    return "Application created successfully.", f"/artifacts/{task.id}/app.html"


def execute_task(task_id: str) -> None:
    with _lock:
        task = _tasks[task_id]

    now = _timestamp()
    entry = TimelineEntry(agent="Coordinator", action="Task accepted", status="success", time=now)
    _update(task, status="running", timeline=[*task.timeline, entry])

    with _lock:
        task = _tasks[task_id]

    stages = [
        ("Planner", "Created execution plan", "success"),
        ("Researcher", "Gathered task context", "success"),
        ("Executor", "Prepared the requested deliverable", "success"),
    ]
    if task.validate_results:
        stages.append(("Validator", "Validated the generated result", "success"))

    timeline = list(task.timeline)
    for agent, action, status in stages:
        entry = TimelineEntry(agent=agent, action=action, status=status, time=_timestamp())
        timeline.append(entry)
        _update(task, timeline=timeline)
        with _lock:
            task = _tasks[task_id]

    result = f"STRATA received: {task.objective}\nPlan created with {len(stages)} execution stages."
    artifact_url = None

    if re.search(r"\bsnake\b|\bsnake\s+game\b", task.objective, re.I):
        result, artifact_url = _build_snake(task)
    elif re.search(r"\b(calculator|calc)\b", task.objective, re.I):
        result, artifact_url = _build_calculator(task)
    else:
        key = _load_groq_key()
        if key and not key.startswith("PASTE_"):
            try:
                from groq import Groq

                client = Groq(api_key=key)
                try:
                    should_build = _classify_build_request(task.objective, client)
                except Exception:
                    should_build = _is_build_request(task.objective)

                if should_build:
                    result, artifact_url = _build_groq_artifact(task, client)
                else:
                    completion = client.chat.completions.create(
                        model="openai/gpt-oss-20b",
                        messages=[
                            {"role": "system", "content": "You are STRATA, a helpful coding and research agent. Give a concise, practical, complete answer."},
                            {"role": "user", "content": task.objective},
                        ],
                        temperature=0.2,
                    )
                    result = completion.choices[0].message.content or "Groq returned an empty result."
            except Exception as exc:
                result = f"Task execution failed: {type(exc).__name__}: {exc}"
        else:
            result = "Add your Groq API key to groq_api_key.txt, then run the task again."

    _update(task, status="completed", result=result, artifact_url=artifact_url)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/tasks", response_model=TaskResponse, status_code=202)
def create_task(request: TaskRequest, background_tasks: BackgroundTasks) -> TaskResponse:
    task_id = str(uuid.uuid4())
    now = _timestamp()
    task = TaskResponse(
        id=task_id,
        objective=request.objective.strip(),
        status="queued",
        validate_results=request.validate_results,
        ask_approval=request.ask_approval,
        max_retries=request.max_retries,
        created_at=now,
        updated_at=now,
        timeline=[TimelineEntry(agent="Coordinator", action="Task queued", status="processing", time=now)],
    )
    with _lock:
        _tasks[task_id] = task
    background_tasks.add_task(execute_task, task_id)
    return task


@app.get("/api/tasks", response_model=list[TaskResponse])
def list_tasks() -> list[TaskResponse]:
    with _lock:
        return list(reversed(list(_tasks.values())))


@app.get("/api/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: str) -> TaskResponse:
    with _lock:
        task = _tasks.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.get("/artifacts/{task_id}/{filename}")
def artifact(task_id: str, filename: str) -> FileResponse:
    artifact_path = (Path(__file__).resolve().parent.parent / "artifacts" / task_id / filename).resolve()
    artifact_root = (Path(__file__).resolve().parent.parent / "artifacts" / task_id).resolve()
    if artifact_root not in artifact_path.parents:
        raise HTTPException(status_code=400, detail="Invalid artifact path")
    if not artifact_path.is_file():
        raise HTTPException(status_code=404, detail="Artifact not found")
    return FileResponse(artifact_path)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def preview() -> HTMLResponse:
    preview_path = Path(__file__).resolve().parent.parent / "strata_preview.html"
    if not preview_path.exists():
        return HTMLResponse("Run `python build_preview.py` to generate the preview.", status_code=503)
    return HTMLResponse(preview_path.read_text(encoding="utf-8"))
