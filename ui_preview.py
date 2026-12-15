"""Preview of every STRATA component using SAMPLE data. Run: streamlit run ui_preview.py
Delete this file once the real app.py exists. Nothing here reflects real agent activity."""
import streamlit as st
from ui.theme import apply_theme
from ui.components import *

st.set_page_config(page_title="STRATA AI", page_icon="🟢", layout="wide")
apply_theme()

st.title("STRATA AI")
st.caption("Multi-agent operations dashboard. Theme preview with sample data.")
render(section_header("Task", "Describe what the agents should accomplish."))
st.text_area("Task", placeholder="Describe your objective...", label_visibility="collapsed")
st.button("Run agents")

c1, c2 = st.columns([1, 1])
with c1:
    render(section_header("Agents"))
    render(agent_card("Planner", "Breaks the task into subtasks", "success", "3 subtasks created"))
    render(agent_card("Executor", "Runs tools", "processing", "Calling tool 2 of 3"))
    render(agent_card("Validator", "Checks results", "waiting"))
    render(agent_card("Researcher", "Gathers information", "failed", "Search tool timed out"))
    render(agent_card("Coordinator", "Manages the workflow", "idle"))
with c2:
    render(section_header("Execution timeline"))
    render(timeline([
        {"agent": "Planner", "action": "Created execution plan", "status": "success", "time": "00:02"},
        {"agent": "Executor", "action": "Running tool", "status": "processing", "time": "00:05"},
        {"agent": "Validator", "action": "Waiting for results", "status": "waiting"},
    ]))
    render(section_header("Tool log"))
    render(tool_log([
        {"time": "12:00:01", "tool": "calculator", "message": "ok"},
        {"time": "12:00:03", "tool": "search", "message": "timeout after 10s", "ok": False},
    ]))
render(error_banner("Search failed after 2 retries. Check your connection and run again."))
