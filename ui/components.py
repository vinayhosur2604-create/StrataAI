"""HTML builders for STRATA components.

The builders return plain strings so they can be unit-tested without Streamlit.
All dynamic text is HTML-escaped, because agent and tool output is untrusted.
"""
from html import escape

STATUSES = {"active", "success", "waiting", "processing", "failed", "idle"}
LABELS = {"active": "Active", "success": "Success", "waiting": "Waiting",
          "processing": "Processing", "failed": "Failed", "idle": "Idle"}


def _status(status: str) -> str:
    s = (status or "idle").lower()
    return s if s in STATUSES else "idle"


def status_badge(status: str, label: str | None = None) -> str:
    s = _status(status)
    return f'<span class="s-badge s-{s}"><span class="s-dot"></span>{escape(label or LABELS[s])}</span>'


def agent_card(name: str, role: str, status: str, detail: str = "") -> str:
    s = _status(status)
    cls = {"active": " active", "processing": " active", "failed": " failed"}.get(s, "")
    body = f'<div class="s-sub">{escape(detail)}</div>' if detail else ""
    return (f'<div class="s-card{cls}"><div class="s-row"><div>'
            f'<p class="s-title">{escape(name)}</p><div class="s-sub">{escape(role)}</div></div>'
            f'{status_badge(s)}</div>{body}</div>')


def timeline(steps: list[dict]) -> str:
    """steps: [{"agent": str, "action": str, "status": str, "time": str (optional)}]"""
    if not steps:
        return '<div class="s-card"><div class="s-sub">No steps yet. Run a task to see the agents work.</div></div>'
    items = []
    for st_ in steps:
        s = _status(st_.get("status", "idle"))
        when = f' <span class="s-sub">{escape(str(st_["time"]))}</span>' if st_.get("time") else ""
        items.append(f'<div class="s-step s-{s}"><div class="who">{escape(str(st_.get("agent", "")))}{when}</div>'
                     f'<div class="what">{escape(str(st_.get("action", "")))}</div></div>')
    return f'<div class="s-timeline">{"".join(items)}</div>'


def tool_log(entries: list[dict]) -> str:
    """entries: [{"time": str, "tool": str, "message": str, "ok": bool}]"""
    if not entries:
        return '<div class="s-log"><div class="line ts">No tool calls yet.</div></div>'
    lines = []
    for e in entries:
        err = "" if e.get("ok", True) else " err"
        lines.append(f'<div class="line{err}"><span class="ts">{escape(str(e.get("time", "")))}</span> '
                     f'<span class="tool">{escape(str(e.get("tool", "")))}</span> {escape(str(e.get("message", "")))}</div>')
    return f'<div class="s-log">{"".join(lines)}</div>'


def error_banner(message: str) -> str:
    return f'<div class="s-banner"><strong>Something went wrong.</strong> {escape(message)}</div>'


def section_header(title: str, subtitle: str = "") -> str:
    sub = f'<div class="s-sub">{escape(subtitle)}</div>' if subtitle else ""
    return f'<div style="margin:18px 0 10px"><p class="s-title" style="font-size:1.25rem">{escape(title)}</p>{sub}</div>'


def render(html: str):
    """Draw any builder output in Streamlit."""
    import streamlit as st
    st.markdown(html, unsafe_allow_html=True)
