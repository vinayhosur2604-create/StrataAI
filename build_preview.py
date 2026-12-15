"""Builds a static preview of the dashboard: python build_preview.py -> strata_preview.html (SAMPLE data)."""
import re, sys
from ui.theme import CSS
from ui.shell import sidebar, topbar, LAYOUT_CSS
from ui.hero import agent_network

EXAMPLES = ["Build a simple calculator", "Build a playable Snake game in Python", "Solve 3x² - 12x + 9 = 0 step by step",
            "Research and summarise a topic into a report", "Analyse a CSV and chart the key trends"]

def build(out="strata_preview.html"):
    css = re.sub(r"</?style>", "", CSS) + LAYOUT_CSS + "html,body{margin:0;background:#050505;color-scheme:dark}"
    menu = "".join(f'<button type="button" onclick="pick(this)">{e}</button>' for e in EXAMPLES)
    play = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"><path d="M6 4l14 8-14 8z"/></svg>'
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><title>STRATA AI</title>
<meta name="claude:search" content="Preview of STRATA AI, a black and neon green multi-agent command-center dashboard with a sidebar, an agent network hero showing planner, researcher, executor, validator and core agents, and a task input panel with a run button. Sample data only.">
<style>{css}</style></head><body><div class="app">{sidebar()}<div class="main">{topbar()}<div class="content">
<section class="hero"><h1>Welcome to <b>STRATA AI</b></h1><p>Intelligent multi-agent system</p>{agent_network()}</section>
<section class="task"><h2>Enter your task or objective</h2>
<textarea id="t" placeholder="Describe your task in detail. STRATA AI will analyse, plan and execute."></textarea>
<div id="run-status" class="run-status" aria-live="polite"></div>
<div class="actions"><details class="dd"><summary>Example tasks</summary><div class="dd-menu">{menu}</div></details>
<details class="dd"><summary>Advanced options</summary><div class="dd-menu adv"><label><input type="checkbox" checked> Validate results before finishing</label><label><input type="checkbox"> Ask approval before sensitive actions</label><label>Max retries <input type="number" value="2" min="0" max="5" style="width:56px;background:#0a0a0a;color:#fff;border:1px solid #262626;border-radius:6px;padding:4px"></label></div></details>
<span class="grow"></span><button class="run" type="button">{play}Run STRATA AI</button></div></section>
</div></div></div>
<dialog id="artifact-modal" class="artifact-modal"><div class="artifact-bar"><span id="artifact-title">Task result</span><button id="close-artifact" type="button" aria-label="Close">×</button></div><iframe id="artifact-frame" title="Generated application"></iframe><pre id="artifact-result" class="artifact-result"></pre></dialog>
<script>
function pick(b){{document.getElementById('t').value=b.textContent;b.closest('details').open=false}}
document.querySelector('button.run').addEventListener('click', async function(){{
  const objective=document.getElementById('t').value.trim();
  const status=document.getElementById('run-status');
  if(!objective){{status.textContent='Enter a task objective first.';status.className='run-status error';return}}
  status.textContent='Starting STRATA...';status.className='run-status';
  try{{
    const response=await fetch('/api/tasks',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{objective,validate_results:true,ask_approval:false,max_retries:2}})}});
    if(!response.ok)throw new Error('Could not start task');
    const task=await response.json();
    status.textContent='Task '+task.id.slice(0,8)+' is running';
    let latest=task;
    for(let i=0;i<30;i++){{
      await new Promise(resolve=>setTimeout(resolve,400));
      const poll=await fetch('/api/tasks/'+task.id);
      latest=await poll.json();
      if(latest.status==='completed'||latest.status==='failed')break;
    }}
    status.textContent=latest.status==='completed'?'Completed: '+latest.result:latest.status;
    const modal=document.getElementById('artifact-modal');
    const frame=document.getElementById('artifact-frame');
    const result=document.getElementById('artifact-result');
    if(latest.status==='completed'&&latest.artifact_url){{
      document.getElementById('artifact-title').textContent='Generated application';
      frame.style.display='block';result.style.display='none';frame.src=latest.artifact_url;
    }}else{{
      document.getElementById('artifact-title').textContent=latest.status==='failed'?'Task failed':'Task result';
      frame.style.display='none';result.style.display='block';result.textContent=latest.result||latest.status;
    }}
    if(modal.open)modal.close();
    modal.showModal();
  }}catch(error){{status.textContent=error.message;status.className='run-status error'}}
}});
document.getElementById('close-artifact').addEventListener('click',()=>document.getElementById('artifact-modal').close());
document.getElementById('artifact-modal').addEventListener('click',(event)=>{{if(event.target.id==='artifact-modal')event.currentTarget.close()}});
</script></body></html>"""
    with open(out, "w", encoding="utf-8") as preview_file:
        preview_file.write(html)
    return out

if __name__ == "__main__":
    print(build(*sys.argv[1:]))
