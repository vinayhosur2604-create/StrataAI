"""Agent network hero (SVG). Node ring colors come from real agent statuses."""
from html import escape

COLORS = {"active": "#00FF66", "success": "#00FF66", "waiting": "#FFC700",
          "processing": "#FFC700", "failed": "#FF4D4D", "idle": "#00C853"}

ICONS = {
    "planner": '<circle cx="12" cy="7" r="4"/><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>',
    "executor": '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/>'
                '<path d="M9 1v3M15 1v3M9 20v3M15 20v3M1 9h3M1 15h3M20 9h3M20 15h3"/>',
    "researcher": '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.35-4.35"/>',
    "validator": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/>',
    "core": '<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/>',
}

# key, title, subtitle, cx, cy, line path from node to core
NODES = [
    ("planner", "PLANNER AGENT", "STRATA 01", 230, 75, "M265,80 Q400,85 468,170"),
    ("executor", "EXECUTOR AGENT", "STRATA 03", 770, 75, "M735,80 Q600,85 532,170"),
    ("researcher", "RESEARCHER AGENT", "STRATA 02", 140, 225, "M178,228 Q330,215 440,238"),
    ("validator", "VALIDATOR AGENT", "STRATA 04", 860, 225, "M822,228 Q670,215 560,238"),
    ("core", "STRATA CORE", "COORDINATOR", 500, 350, None),
]


def _node(key, title, sub, cx, cy, color):
    return (f'<g><circle cx="{cx}" cy="{cy}" r="38" fill="#0b0b0b" stroke="{color}" stroke-width="1.6" '
            f'filter="url(#glow)"/><g transform="translate({cx-14},{cy-14}) scale(1.17)" fill="none" '
            f'stroke="{color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{ICONS[key]}</g>'
            f'<text x="{cx}" y="{cy+62}" text-anchor="middle" class="hn-t">{escape(title)}</text>'
            f'<text x="{cx}" y="{cy+81}" text-anchor="middle" class="hn-s" fill="{color}">{escape(sub)}</text></g>')


def agent_network(statuses: dict | None = None) -> str:
    """statuses: {"planner": "success", "executor": "processing", ...}. Missing keys are idle."""
    statuses = statuses or {}
    lines, nodes = [], []
    for key, title, sub, cx, cy, path in NODES:
        color = COLORS.get((statuses.get(key) or "idle").lower(), COLORS["idle"])
        if path:
            lines.append(f'<path d="{path}" class="flow" stroke="{color}"/>')
        nodes.append(_node(key, title, sub, cx, cy, color))
    rings = "".join(f'<ellipse cx="500" cy="262" rx="{rx}" ry="{rx*0.27:.0f}" fill="none" stroke="#00FF66" '
                    f'stroke-opacity="{op}" stroke-width="{w}"/>' for rx, op, w in
                    [(300, .10, 1), (240, .16, 1), (180, .28, 1), (120, .75, 3), (80, .4, 1.5)])
    cube = ('<g filter="url(#glow)"><polygon points="500,118 560,150 500,182 440,150" fill="#00FF66" fill-opacity=".30" stroke="#00FF66"/>'
            '<polygon points="440,150 500,182 500,250 440,218" fill="#00C853" fill-opacity=".14" stroke="#00FF66"/>'
            '<polygon points="560,150 500,182 500,250 560,218" fill="#00FF66" fill-opacity=".20" stroke="#00FF66"/></g>'
            '<line x1="500" y1="250" x2="500" y2="268" stroke="#00FF66" stroke-width="2" filter="url(#glow)"/>')
    return (f'<svg viewBox="0 0 1000 450" class="hero-svg" role="img" aria-label="Agent network">'
            '<defs><filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/>'
            '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            '<radialGradient id="pool" cx="50%" cy="58%" r="45%"><stop offset="0" stop-color="#00FF66" stop-opacity=".22"/>'
            '<stop offset="1" stop-color="#00FF66" stop-opacity="0"/></radialGradient></defs>'
            '<rect width="1000" height="450" fill="url(#pool)"/>'
            f'{rings}{"".join(lines)}{cube}{"".join(nodes)}</svg>')
