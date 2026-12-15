"""Sidebar, top bar and page layout CSS matching the STRATA AI mockup."""
from html import escape

def _i(d):  # 24x24 stroke icon
    return (f'<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{d}</svg>')

NAV = [
    ("Dashboard", '<path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 22V12h6v10"/>'),
    ("New task", '<circle cx="12" cy="12" r="10"/><path d="M12 8v8M8 12h8"/>'),
    ("Task library", '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8h8M8 12h8M8 16h5"/>'),
    ("Agent network", '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4"/>'),
    ("Tools", '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>'),
    ("Memory", '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>'),
    ("Analytics", '<path d="M18 20V10M12 20V4M6 20v-6"/>'),
    ("Settings", '<circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="9" stroke-dasharray="3.4 2.6"/>'),
]

def sidebar(active="Dashboard", core_status="Online", core_detail="System operational") -> str:
    items = "".join(f'<a class="nav{" on" if n == active else ""}" href="#" aria-current="{"page" if n == active else "false"}">'
                    f'{_i(d)}<span>{escape(n)}</span></a>' for n, d in NAV)
    return ('<aside class="side"><div class="brand"><div class="brand-t">STRATA <b>AI</b></div>'
            '<div class="brand-s">Think. Collaborate. Execute.</div></div>'
            f'<nav>{items}</nav>'
            f'<div class="core-card"><div class="cc-t">STRATA CORE</div><div class="cc-s"><i class="s-dot"></i>{escape(core_status)}</div>'
            f'<div class="cc-d">{escape(core_detail)}</div></div></aside>')

def topbar(status_text="All systems operational", user="SA") -> str:
    return ('<header class="top"><div class="sys"><i class="s-dot"></i><div><div class="sys-l">System status</div>'
            f'<div class="sys-v">{escape(status_text)}</div></div></div><div class="avatar">{escape(user)}</div></header>')

LAYOUT_CSS = """
*{box-sizing:border-box}
html,body{width:100%;min-width:320px}
.app{display:grid;grid-template-columns:268px minmax(0,1fr);height:100svh;min-height:620px;background:var(--bg);overflow:hidden}
.side{background:#080808;border-right:1px solid var(--border);padding:22px 16px;display:flex;flex-direction:column;gap:26px;min-height:0}
.brand-t{font-size:1.9rem;font-weight:700;letter-spacing:.01em;line-height:1}
.brand-t b{color:var(--neon);font-weight:700}
.brand-s{color:var(--muted);font-size:.85rem;margin-top:6px}
nav{display:flex;flex-direction:column;gap:6px}
.nav{display:flex;align-items:center;gap:14px;padding:12px 14px;border-radius:12px;color:#d6d6d6;text-decoration:none;font-size:1.02rem;border:1px solid transparent;transition:background .2s,color .2s,border-color .2s}
.nav:hover{background:#121212;color:#fff}
.nav.on{background:rgba(0,255,102,.09);color:var(--neon);border-color:rgba(0,255,102,.22)}
.nav:focus-visible{outline:2px solid var(--neon);outline-offset:2px}
.core-card{margin-top:auto;border:1px solid var(--border);background:var(--panel);border-radius:14px;padding:14px 16px}
.cc-t{color:var(--neon);font-weight:500}.cc-s{display:flex;align-items:center;gap:8px;margin:8px 0 4px;color:var(--neon);font-size:.9rem}
.cc-s .s-dot{background:var(--neon);box-shadow:0 0 8px var(--neon)}.cc-d{color:var(--muted);font-size:.88rem}
.main{display:flex;flex-direction:column;min-width:0;min-height:0}
.top{display:flex;align-items:center;justify-content:flex-end;gap:22px;padding:16px 28px;min-height:76px}
.sys{display:flex;align-items:center;gap:12px}.sys .s-dot{background:var(--neon);box-shadow:0 0 8px var(--neon);width:10px;height:10px;border-radius:50%}
.sys-l{font-size:.85rem}.sys-v{color:var(--neon);font-size:.85rem}
.avatar{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;background:var(--card);border:1px solid var(--border);color:var(--neon);font-weight:500}
.content{padding:0 28px 28px;display:grid;grid-template-rows:minmax(300px,1fr) auto;gap:20px;flex:1;min-height:0;overflow:hidden}
.hero{position:relative;min-height:0;display:flex;flex-direction:column;background:radial-gradient(ellipse at 50% 70%,rgba(0,255,102,.07),transparent 60%),#070707;border:1px solid var(--border);border-radius:18px;padding:18px 16px 6px;overflow:hidden}
.hero h1{text-align:center;margin:0;font-size:2.4rem}.hero h1 b{color:var(--neon)}
.hero p{text-align:center;margin:6px 0 0;font-size:1.15rem;color:#e8e8e8}
.hero-svg{width:100%;height:calc(100% - 76px);min-height:220px;display:block;max-width:980px;margin:0 auto}
.hn-t{fill:#fff;font-size:13px;font-family:inherit}.hn-s{font-size:12.5px;font-family:inherit}
.flow{fill:none;stroke-width:1.2;stroke-dasharray:5 5;opacity:.8;animation:flow 1.6s linear infinite}
@keyframes flow{to{stroke-dashoffset:-20}}
.task{background:var(--panel);border:1px solid var(--border);border-radius:18px;padding:18px 22px}
.task h2{margin:0 0 14px;font-size:1.25rem;font-weight:500}
.task textarea{width:100%;box-sizing:border-box;min-height:120px;background:#0a0a0a;color:#fff;border:1px solid rgba(0,255,102,.35);border-radius:12px;padding:16px;font:inherit;resize:vertical;transition:box-shadow .2s,border-color .2s}
.task textarea:focus{outline:none;border-color:var(--neon);box-shadow:0 0 0 3px rgba(0,255,102,.15)}
.run-status{min-height:20px;margin-top:12px;color:var(--neon);font-size:.9rem}.run-status.error{color:var(--error)}
.actions{display:flex;gap:14px;align-items:flex-start;margin-top:8px;flex-wrap:wrap}
.actions .grow{flex:1}
details.dd{position:relative}
details.dd summary{list-style:none;cursor:pointer;display:flex;align-items:center;gap:10px;padding:13px 18px;border:1px solid var(--border);background:#0e0e0e;border-radius:12px;color:#ddd}
details.dd summary::-webkit-details-marker{display:none}
details.dd[open] summary,details.dd summary:hover{border-color:rgba(0,255,102,.45)}
.dd-menu{position:absolute;z-index:5;top:calc(100% + 6px);left:0;min-width:300px;background:var(--card);border:1px solid var(--border);border-radius:12px;padding:6px}
.dd-menu button{display:block;width:100%;text-align:left;background:none;border:0;color:#ddd;font:inherit;padding:10px 12px;border-radius:8px;cursor:pointer}
.dd-menu button:hover{background:rgba(0,255,102,.09);color:var(--neon)}
.adv{padding:12px 14px;color:var(--muted);font-size:.9rem;display:grid;gap:8px;min-width:260px}
.adv label{display:flex;gap:8px;align-items:center;color:#ddd}
button.run{display:flex;align-items:center;gap:10px;background:var(--neon);color:#031a0b;font:inherit;font-weight:700;border:0;border-radius:12px;padding:14px 28px;cursor:pointer;box-shadow:0 0 22px rgba(0,255,102,.28);transition:box-shadow .2s,transform .15s}
button.run:hover{box-shadow:0 0 32px rgba(0,255,102,.5);transform:translateY(-1px)}
button.run:focus-visible{outline:2px solid #fff;outline-offset:2px}
.artifact-modal{width:min(760px,calc(100vw - 32px));height:min(620px,calc(100vh - 32px));padding:0;border:1px solid var(--border);border-radius:14px;background:#090909;color:#fff;overflow:hidden}.artifact-modal::backdrop{background:rgba(0,0,0,.78);backdrop-filter:blur(6px)}.artifact-bar{height:48px;padding:0 10px 0 16px;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid var(--border);font-weight:600}.artifact-bar button{width:36px;height:36px;border:1px solid var(--border);border-radius:8px;background:#151515;color:#fff;font-size:1.4rem;cursor:pointer}.artifact-modal iframe{width:100%;height:calc(100% - 48px);border:0;background:#080b09}.artifact-result{display:none;height:calc(100% - 48px);margin:0;padding:24px;overflow:auto;white-space:pre-wrap;word-break:break-word;font:500 .98rem/1.65 'JetBrains Mono',Consolas,monospace;color:#e9f6ee;background:#090909}
@media(max-width:1100px){.app{grid-template-columns:220px minmax(0,1fr)}.side{padding:18px 12px}.nav{padding:11px 10px}.content{padding-left:18px;padding-right:18px}.hero-svg{max-height:380px}}
@media(max-width:900px){.app{grid-template-columns:minmax(0,1fr);height:auto;min-height:100svh;overflow:visible}.side{width:100%;max-width:100%;min-width:0;position:sticky;top:0;z-index:20;flex-direction:row;align-items:center;gap:10px;padding:10px 12px;border-right:0;border-bottom:1px solid var(--border);overflow:hidden}
 .brand{min-width:0}.brand-t{font-size:1.35rem}.brand-s{display:none}nav{flex:1;min-width:0;max-width:100%;flex-direction:row;overflow-x:auto;overflow-y:hidden;width:auto}.nav{flex:none;padding:9px 10px;font-size:.92rem}.nav span{white-space:nowrap}.core-card{display:none}.top{min-height:58px;padding:10px 14px}.main{width:100%;max-width:100%;overflow:hidden}.content{display:flex;flex-direction:column;width:100%;height:auto;min-height:0;padding:0 14px 18px;overflow:visible}.hero h1{font-size:1.55rem}.hero-svg{height:auto;min-height:0;max-height:none}.task textarea{min-height:110px}.dd-menu{max-width:calc(100vw - 28px)}}
@media(max-width:560px){.side{align-items:flex-start}.brand{width:100%}nav{width:100%;flex-basis:100%;margin-left:-4px}.nav{gap:7px}.nav svg{width:18px;height:18px}.top{justify-content:space-between}.hero{padding:14px 8px 2px}.hero h1{font-size:1.25rem}.hero p{font-size:.9rem}.task{padding:16px}.task h2{font-size:1.05rem}.actions{display:grid;grid-template-columns:1fr 1fr}.actions .grow{display:none}.actions details{width:100%}.actions details summary{justify-content:center;padding:12px 8px}.dd-menu{min-width:0;width:100%}.adv{min-width:0}.run{grid-column:1/-1;width:100%;justify-content:center}}
@media(prefers-reduced-motion:reduce){.flow{animation:none}}
"""
