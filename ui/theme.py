"""STRATA AI black-and-green theme. Call apply_theme() once at the top of every page."""

PALETTE = {
    "bg": "#050505",
    "panel": "#101010",
    "card": "#171717",
    "neon": "#00FF66",
    "emerald": "#00C853",
    "text": "#FFFFFF",
    "muted": "#A0A0A0",
    "border": "#262626",
    "warn": "#FFC700",
    "error": "#FF4D4D",
    "idle": "#6B6B6B",
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
  --bg:#050505; --panel:#101010; --card:#171717;
  --neon:#00FF66; --emerald:#00C853;
  --text:#FFFFFF; --muted:#A0A0A0; --border:#262626;
  --warn:#FFC700; --error:#FF4D4D; --idle:#6B6B6B;
}

html, body, .stApp { background: var(--bg); color: var(--text);
  font-family: 'Space Grotesk', 'Segoe UI', system-ui, sans-serif; }
.block-container { padding-top: 2rem; max-width: 1280px; }
h1, h2, h3, h4 { font-family: 'Space Grotesk', 'Segoe UI', sans-serif; letter-spacing: -0.01em; }
h1 { font-weight: 700; }
p, li, label, .stMarkdown { color: var(--text); }
small, .muted { color: var(--muted); }

[data-testid="stSidebar"] { background: var(--panel); border-right: 1px solid var(--border); }
header[data-testid="stHeader"] { background: transparent; }

/* Inputs */
.stTextArea textarea, .stTextInput input, .stSelectbox div[data-baseweb="select"] > div {
  background: var(--card) !important; color: var(--text) !important;
  border: 1px solid var(--border) !important; border-radius: 12px !important;
  transition: border-color .2s, box-shadow .2s; }
.stTextArea textarea:focus, .stTextInput input:focus {
  border-color: var(--neon) !important; box-shadow: 0 0 0 3px rgba(0,255,102,.15) !important; }

/* Primary action */
.stButton > button, .stDownloadButton > button {
  background: var(--neon); color: #031a0b; font-weight: 700; border: 0;
  border-radius: 10px; padding: .6rem 1.4rem;
  box-shadow: 0 0 18px rgba(0,255,102,.25); transition: box-shadow .2s, transform .15s; }
.stButton > button:hover { box-shadow: 0 0 28px rgba(0,255,102,.45); transform: translateY(-1px); color:#031a0b; }
.stButton > button:focus-visible { outline: 2px solid var(--text); outline-offset: 2px; }
.stButton > button:disabled { background: var(--card); color: var(--idle); box-shadow: none; }

/* Tabs, expanders, metrics */
.stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid var(--border); }
.stTabs [data-baseweb="tab"] { color: var(--muted); }
.stTabs [aria-selected="true"] { color: var(--neon) !important; }
.stTabs [data-baseweb="tab-highlight"] { background: var(--neon) !important; }
[data-testid="stExpander"] { background: var(--card); border: 1px solid var(--border); border-radius: 12px; }
[data-testid="stMetric"] { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 14px 16px; }
[data-testid="stMetricValue"] { color: var(--neon); }
.stProgress > div > div > div > div { background: linear-gradient(90deg, var(--emerald), var(--neon)); }

/* STRATA components */
.s-card { background: var(--card); border: 1px solid var(--border); border-radius: 14px;
  padding: 16px 18px; margin-bottom: 12px; }
.s-card.active { border-color: rgba(0,255,102,.55); box-shadow: 0 0 22px rgba(0,255,102,.12); }
.s-card.failed { border-color: rgba(255,77,77,.55); }
.s-panel { background: var(--panel); border: 1px solid var(--border); border-radius: 16px; padding: 18px 20px; }
.s-title { font-size: 1.05rem; font-weight: 700; margin: 0; }
.s-sub { color: var(--muted); font-size: .88rem; margin-top: 2px; }
.s-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; }

.s-badge { display: inline-flex; align-items: center; gap: 8px; font-size: .8rem; font-weight: 500;
  padding: 3px 10px; border-radius: 999px; border: 1px solid var(--border); background: var(--panel); }
.s-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.s-success .s-dot, .s-active .s-dot { background: var(--neon); box-shadow: 0 0 8px var(--neon); }
.s-success, .s-active { color: var(--neon); border-color: rgba(0,255,102,.35); }
.s-waiting .s-dot, .s-processing .s-dot { background: var(--warn); box-shadow: 0 0 8px var(--warn); }
.s-waiting, .s-processing { color: var(--warn); border-color: rgba(255,199,0,.35); }
.s-failed .s-dot { background: var(--error); box-shadow: 0 0 8px var(--error); }
.s-failed { color: var(--error); border-color: rgba(255,77,77,.35); }
.s-idle .s-dot { background: var(--idle); }
.s-idle { color: var(--muted); }
.s-processing .s-dot, .s-active .s-dot { animation: s-pulse 1.4s ease-in-out infinite; }
@keyframes s-pulse { 50% { opacity: .35; } }

.s-timeline { border-left: 1px solid var(--border); margin-left: 6px; padding-left: 18px; }
.s-step { position: relative; padding: 4px 0 14px; }
.s-step::before { content:''; position:absolute; left:-24px; top:9px; width:11px; height:11px;
  border-radius:50%; background: var(--idle); border: 2px solid var(--bg); }
.s-step.s-success::before, .s-step.s-active::before { background: var(--neon); }
.s-step.s-processing::before, .s-step.s-waiting::before { background: var(--warn); }
.s-step.s-failed::before { background: var(--error); }
.s-step .who { font-weight: 700; }
.s-step .what { color: var(--muted); font-size: .9rem; }

.s-log { font-family: 'JetBrains Mono', Consolas, monospace; font-size: .82rem; background: #0a0a0a;
  border: 1px solid var(--border); border-radius: 12px; padding: 12px 14px; max-height: 320px; overflow: auto; }
.s-log .line { padding: 2px 0; white-space: pre-wrap; word-break: break-word; }
.s-log .ts { color: var(--idle); } .s-log .tool { color: var(--neon); } .s-log .err { color: var(--error); }

.s-banner { border: 1px solid rgba(255,77,77,.5); background: rgba(255,77,77,.08); border-radius: 12px;
  padding: 12px 16px; color: #ffb3b3; margin-bottom: 12px; }

@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
@media (max-width: 768px) { .block-container { padding: 1rem; } .s-row { flex-direction: column; align-items: flex-start; } }
</style>
"""


def apply_theme():
    """Inject the global CSS. Call right after st.set_page_config()."""
    import streamlit as st
    st.markdown(CSS, unsafe_allow_html=True)
