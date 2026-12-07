"""Design system: palet warna, CSS kustom, template Plotly, dan komponen UI."""
from __future__ import annotations

import html
import uuid

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# ---------------------------------------------------------------------------
# Palet warna
# ---------------------------------------------------------------------------
C = {
    "primary": "#0F2A4A",      # midnight navy
    "primary_2": "#1D3E6E",    # navy lebih terang
    "accent": "#14A39A",       # teal
    "accent_soft": "#D5F0EC",
    "sky": "#7CC4E4",          # soft sky blue
    "sky_soft": "#E6F3FA",
    "sand": "#E9DCC4",         # warm sand
    "sand_dark": "#C9A86A",
    "cream": "#F6F1E7",
    "bg": "#F7F7F4",           # off-white hangat
    "card": "#FFFFFF",
    "text": "#0F1E33",
    "text_2": "#667085",
    "border": "#E6E8EC",
    "grid": "#EEF0F3",
    "success": "#1E9E6A",
    "warning": "#E0A23B",
    "danger": "#C8553D",
}
DEST_COLORS = {"Bali": C["primary_2"], "Malang": C["accent"], "Yogyakarta": C["sand_dark"]}
MODE_COLORS = {"Couples": C["primary_2"], "Family": C["accent"], "Friends": C["sky"],
               "Solo": C["sand_dark"], "Business": "#98A2B3"}
ORIGIN_COLORS = {"Internasional": C["primary_2"], "Domestik": C["accent"], "Tidak Diketahui": "#B8BEC8"}
GEO_COLORS = {"Indonesia": C["accent"], "Asia (non-Indonesia)": C["sky"], "Australia & Oceania": C["primary_2"],
              "Europe": C["sand_dark"], "America": "#7A8CA8", "Africa": "#C9B79A", "Tidak diketahui": "#D0D5DD"}
GROUP_COLORS = {"Star Attraction": C["primary"], "Potential / Hidden Gem": C["accent"],
                "Needs Improvement": C["warning"], "Lower Priority": "#B8BEC8"}
RATING_COLORS = {1: C["danger"], 2: "#E3937F", 3: C["sand"], 4: C["sky"], 5: C["primary_2"]}
SEQ = [[0, "#F4F8FB"], [0.35, C["sky"]], [0.7, C["primary_2"]], [1, C["primary"]]]
DIVERGING = [[0, C["warning"]], [0.5, "#FFFFFF"], [1, C["primary_2"]]]

FONT = "Inter, 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"

# ---------------------------------------------------------------------------
# Template Plotly
# ---------------------------------------------------------------------------
_tpl = go.layout.Template()
_tpl.layout = go.Layout(
    font=dict(family=FONT, size=12.5, color=C["text"]),
    title=dict(font=dict(family="'Plus Jakarta Sans', Inter, sans-serif", size=15, color=C["text"], weight=700),
               x=0, xanchor="left", xref="container", y=0.985, yanchor="top", yref="container", pad=dict(l=4, t=4)),
    paper_bgcolor="white", plot_bgcolor="white",
    colorway=[C["primary_2"], C["accent"], C["sand_dark"], C["sky"], "#98A2B3", C["warning"]],
    margin=dict(l=10, r=10, t=72, b=10),
    xaxis=dict(gridcolor=C["grid"], zeroline=False, linecolor=C["border"], ticks="",
               title=dict(font=dict(size=12, color=C["text_2"])), tickfont=dict(color=C["text_2"])),
    yaxis=dict(gridcolor=C["grid"], zeroline=False, linecolor=C["border"], ticks="",
               title=dict(font=dict(size=12, color=C["text_2"])), tickfont=dict(color=C["text_2"])),
    legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0,
                font=dict(size=11.5, color=C["text_2"]), bgcolor="rgba(0,0,0,0)", title=dict(text="")),
    hoverlabel=dict(bgcolor="white", bordercolor=C["border"], font=dict(family=FONT, size=12, color=C["text"])),
    bargap=0.28,
)
pio.templates["tourism"] = _tpl
pio.templates.default = "plotly_white+tourism"

PLOT_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
               "toImageButtonOptions": {"format": "png", "scale": 2}}


def show(fig, height: int | None = None):
    if height:
        fig.update_layout(height=height)
    st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG, theme=None)


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');

html, body, [class*="css"], .stMarkdown, .stText, p, li, label, input, textarea, select, button {{
    font-family: {FONT};
}}
.stApp {{ background: {C['bg']}; color: {C['text']}; }}
.block-container {{ padding-top: 2.2rem; padding-bottom: 2rem; max-width: 1320px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
#MainMenu, footer {{ visibility: hidden; }}
h1, h2, h3, h4 {{ font-family: 'Plus Jakarta Sans', Inter, system-ui, sans-serif; color: {C['text']}; letter-spacing: -0.01em; }}

/* Sidebar */
section[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, {C['primary']} 0%, #0B2140 100%);
    border-right: none;
}}
section[data-testid="stSidebar"] * {{ color: #DCE4EE; }}
section[data-testid="stSidebar"] .stMarkdown p {{ font-size: 0.84rem; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {{
    border-radius: 10px; padding: 0.35rem 0.7rem; margin: 1px 0;
}}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {{ background: rgba(255,255,255,0.06); }}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {{
    background: rgba(20,163,154,0.18); box-shadow: inset 3px 0 0 {C['accent']};
}}
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] span {{ color: #E8EEF5 !important; font-weight: 500; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNavSeparator"] {{ border-color: rgba(255,255,255,0.08); }}
section[data-testid="stSidebar"] header, section[data-testid="stSidebar"] [data-testid="stNavSectionHeader"] {{
    color: #8FA3BA !important; font-size: 0.7rem; letter-spacing: 0.08em; text-transform: uppercase;
}}
section[data-testid="stSidebar"] [data-baseweb="select"] > div,
section[data-testid="stSidebar"] [data-baseweb="input"] > div {{
    background: rgba(255,255,255,0.06); border-color: rgba(255,255,255,0.14);
}}
section[data-testid="stSidebar"] [data-baseweb="tag"] {{ background: {C['accent']} !important; }}
section[data-testid="stSidebar"] [data-baseweb="tag"] span {{ color: white !important; }}
section[data-testid="stSidebar"] .stButton button {{
    background: transparent; border: 1px solid rgba(255,255,255,0.25); color: #E8EEF5; width: 100%;
    border-radius: 10px;
}}
section[data-testid="stSidebar"] .stButton button:hover {{ border-color: {C['accent']}; color: white; }}
section[data-testid="stSidebar"] [data-testid="stSlider"] [role="slider"] {{ background: {C['accent']}; }}

.sb-brand {{ display:flex; gap:12px; align-items:center; padding: 4px 4px 14px 4px; }}
.sb-logo {{ width:40px; height:40px; border-radius:12px; display:grid; place-items:center;
    background: linear-gradient(135deg, {C['accent']} 0%, {C['sky']} 100%); }}
.sb-title {{ font-family:'Plus Jakarta Sans', Inter, system-ui, -apple-system, 'Segoe UI', sans-serif; font-weight:800; font-size:1.02rem; color:white !important; line-height:1.15; }}
.sb-sub {{ font-size:0.72rem; color:#8FA3BA !important; letter-spacing:0.04em; }}
.sb-label {{ font-size:0.7rem; letter-spacing:0.09em; text-transform:uppercase; color:#8FA3BA !important;
    margin: 18px 0 6px 0; font-weight:600; }}
.sb-info {{ background: rgba(255,255,255,0.05); border:1px solid rgba(255,255,255,0.08);
    border-radius:12px; padding:12px 14px; font-size:0.78rem; line-height:1.55; }}
.sb-info b {{ color: white !important; }}

[data-testid="stSidebarHeader"] {{ padding-top: 1.2rem; padding-bottom: 0.6rem; height:auto; }}
img[data-testid="stSidebarLogo"], [data-testid="stSidebarHeader"] img {{ height: 46px !important; max-width: 230px; }}

/* Header */
.pg-eyebrow {{ font-size:0.74rem; font-weight:700; letter-spacing:0.12em; text-transform:uppercase; color:{C['accent']}; }}
.pg-title {{ font-family:'Plus Jakarta Sans', Inter, system-ui, -apple-system, 'Segoe UI', sans-serif; font-size:2.05rem; font-weight:800; color:{C['text']};
    line-height:1.15; margin: 6px 0 8px 0; letter-spacing:-0.02em; }}
.pg-sub {{ color:{C['text_2']}; font-size:0.98rem; max-width: 860px; line-height:1.6; }}
.chips {{ display:flex; flex-wrap:wrap; gap:8px; margin-top:14px; }}
.chip {{ background:{C['card']}; border:1px solid {C['border']}; color:{C['text_2']}; border-radius:999px;
    padding:4px 12px; font-size:0.78rem; font-weight:500; }}
.chip b {{ color:{C['text']}; font-weight:600; }}
.chip.teal {{ background:{C['accent_soft']}; border-color:transparent; color:#0D6E68; }}
.chip.sand {{ background:{C['cream']}; border-color:{C['sand']}; color:#7A5E2C; }}
.pg-divider {{ height:1px; background:{C['border']}; margin: 22px 0 22px 0; }}

/* KPI */
.kpi {{ background:{C['card']}; border:1px solid {C['border']}; border-radius:16px; padding:18px 18px 16px 18px;
    box-shadow: 0 1px 2px rgba(16,24,40,0.04), 0 4px 14px rgba(16,24,40,0.03); height:100%; }}
.kpi-top {{ display:flex; justify-content:space-between; align-items:center; }}
.kpi-label {{ font-size:0.76rem; color:{C['text_2']}; font-weight:600; letter-spacing:0.02em; }}
.kpi-icon {{ width:30px; height:30px; border-radius:9px; display:grid; place-items:center; background:{C['sky_soft']}; }}
.kpi-value {{ font-family:'Plus Jakarta Sans', Inter, system-ui, -apple-system, 'Segoe UI', sans-serif; font-size:1.75rem; font-weight:800; color:{C['text']};
    margin-top:8px; letter-spacing:-0.02em; line-height:1.1; }}
.kpi-value small {{ font-size:0.95rem; color:{C['text_2']}; font-weight:600; }}
.kpi-desc {{ font-size:0.76rem; color:{C['text_2']}; margin-top:6px; line-height:1.4; }}
.kpi-delta {{ display:inline-block; font-size:0.72rem; font-weight:600; padding:1px 8px; border-radius:999px; margin-top:6px; }}
.kpi-delta.up {{ background:#E3F4EC; color:{C['success']}; }}
.kpi-delta.down {{ background:#FBEAE5; color:{C['danger']}; }}
.kpi-delta.flat {{ background:{C['grid']}; color:{C['text_2']}; }}

/* Section */
.sec {{ margin: 10px 0 12px 0; }}
.sec-title {{ font-family:'Plus Jakarta Sans', Inter, system-ui, -apple-system, 'Segoe UI', sans-serif; font-size:1.18rem; font-weight:700; color:{C['text']}; }}
.sec-cap {{ font-size:0.86rem; color:{C['text_2']}; margin-top:2px; }}

/* Cards (st.container dengan key card-*) */
div[class*="st-key-card"] {{
    background:{C['card']}; border:1px solid {C['border']}; border-radius:16px; padding:16px 18px 10px 18px;
    box-shadow: 0 1px 2px rgba(16,24,40,0.04), 0 4px 14px rgba(16,24,40,0.03);
}}

/* Insight */
.insight {{ border-radius:14px; padding:14px 16px; border:1px solid {C['border']}; background:{C['card']};
    border-left: 4px solid {C['accent']}; height:100%; }}
.insight.navy {{ border-left-color:{C['primary_2']}; }}
.insight.sand {{ border-left-color:{C['sand_dark']}; background:#FFFDF8; }}
.insight.warn {{ border-left-color:{C['warning']}; background:#FFFBF3; }}
.insight.soft {{ background:{C['sky_soft']}; border-color:transparent; border-left-color:{C['primary_2']}; }}
.insight-k {{ font-size:0.7rem; font-weight:700; letter-spacing:0.1em; text-transform:uppercase; color:{C['accent']}; }}
.insight.navy .insight-k, .insight.soft .insight-k {{ color:{C['primary_2']}; }}
.insight.sand .insight-k {{ color:#8F6D2F; }}
.insight.warn .insight-k {{ color:#A86F12; }}
.insight-t {{ font-weight:700; font-size:0.96rem; color:{C['text']}; margin:4px 0 4px 0; line-height:1.35; }}
.insight-b {{ font-size:0.86rem; color:#475467; line-height:1.55; }}

/* Stat tile untuk uji statistik */
.stat-grid {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap:10px; }}
.stat {{ background:{C['bg']}; border-radius:12px; padding:10px 12px; }}
.stat-l {{ font-size:0.7rem; color:{C['text_2']}; font-weight:600; text-transform:uppercase; letter-spacing:0.06em; }}
.stat-v {{ font-family:'Plus Jakarta Sans', Inter, system-ui, -apple-system, 'Segoe UI', sans-serif; font-size:1.2rem; font-weight:800; color:{C['text']}; }}
.badge {{ display:inline-block; padding:3px 10px; border-radius:999px; font-size:0.74rem; font-weight:700; }}
.badge.ok {{ background:#E3F4EC; color:{C['success']}; }}
.badge.warn {{ background:#FDF1DC; color:#A86F12; }}
.badge.info {{ background:{C['sky_soft']}; color:{C['primary_2']}; }}
.badge.danger {{ background:#FBEAE5; color:{C['danger']}; }}

/* Rank list */
.rank {{ display:flex; gap:16px; padding:16px 0; border-bottom:1px solid {C['border']}; }}
.rank:last-child {{ border-bottom:none; }}
.rank-n {{ font-family:'Plus Jakarta Sans', Inter, system-ui, -apple-system, 'Segoe UI', sans-serif; font-size:1.6rem; font-weight:800; color:{C['accent']}; min-width:42px; line-height:1; }}
.rank-t {{ font-weight:700; color:{C['text']}; font-size:1rem; }}
.rank-b {{ color:#475467; font-size:0.88rem; line-height:1.55; margin-top:3px; }}
.rank-e {{ margin-top:6px; }}

/* Dest cards */
.dest {{ border-radius:16px; padding:18px; background:{C['card']}; border:1px solid {C['border']}; height:100%;
    box-shadow: 0 1px 2px rgba(16,24,40,0.04); }}
.dest-h {{ display:flex; align-items:center; gap:10px; }}
.dest-dot {{ width:12px; height:12px; border-radius:4px; }}
.dest-name {{ font-family:'Plus Jakarta Sans', Inter, system-ui, -apple-system, 'Segoe UI', sans-serif; font-weight:800; font-size:1.15rem; }}
.dest-metrics {{ display:grid; grid-template-columns: 1fr 1fr 1fr; gap:8px; margin:14px 0; }}
.dm-v {{ font-family:'Plus Jakarta Sans', Inter, system-ui, -apple-system, 'Segoe UI', sans-serif; font-weight:800; font-size:1.15rem; }}
.dm-l {{ font-size:0.7rem; color:{C['text_2']}; }}
.dest-k {{ font-size:0.7rem; font-weight:700; letter-spacing:0.08em; text-transform:uppercase; color:{C['text_2']}; margin-top:10px; }}
.dest-p {{ font-size:0.86rem; color:#344054; line-height:1.55; margin-top:3px; }}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {{ gap: 4px; border-bottom: 1px solid {C['border']}; }}
.stTabs [data-baseweb="tab"] {{ padding: 8px 14px; font-weight:600; color:{C['text_2']}; }}
.stTabs [aria-selected="true"] {{ color:{C['primary']} !important; }}
.stTabs [data-baseweb="tab-highlight"] {{ background:{C['accent']}; }}

/* Widgets in main */
[data-testid="stExpander"] {{ border:1px solid {C['border']}; border-radius:14px; background:{C['card']}; }}
[data-testid="stDataFrame"] {{ border-radius: 12px; }}
.stDownloadButton button {{ background:{C['primary']}; color:white; border-radius:10px; border:none; font-weight:600; }}
.stDownloadButton button:hover {{ background:{C['primary_2']}; color:white; }}

.answer {{ background: linear-gradient(135deg, {C['primary']} 0%, #16406B 100%); border-radius:18px;
    padding:20px 24px; color:#E8EEF5; margin-bottom:6px; box-shadow: 0 6px 20px rgba(15,42,74,0.14); }}
.answer-k {{ font-size:0.72rem; font-weight:700; letter-spacing:0.12em; text-transform:uppercase; color:#7FDCD3; }}
.answer-q {{ font-family:'Plus Jakarta Sans', Inter, system-ui, sans-serif; font-weight:800; font-size:1.12rem; color:white;
    margin:4px 0 10px 0; line-height:1.35; }}
.answer ul {{ margin:0; padding-left:1.1rem; }}
.answer li {{ font-size:0.9rem; line-height:1.6; color:#DCE4EE; margin-bottom:4px; }}
.answer li b {{ color:white; }}
.rm-card {{ background:{C['card']}; border:1px solid {C['border']}; border-radius:16px; padding:16px 18px; height:100%;
    box-shadow: 0 1px 2px rgba(16,24,40,0.04); border-top:4px solid {C['accent']}; }}
.rm-n {{ font-size:0.7rem; font-weight:800; letter-spacing:0.1em; color:{C['accent']}; text-transform:uppercase; }}
.rm-q {{ font-family:'Plus Jakarta Sans', Inter, system-ui, sans-serif; font-weight:700; font-size:0.95rem; color:{C['text']};
    margin:4px 0 8px 0; line-height:1.35; }}
.rm-a {{ font-size:0.84rem; color:#475467; line-height:1.55; }}
.strat {{ display:grid; grid-template-columns: 190px 1fr 1fr; gap:0; border:1px solid {C['border']}; border-radius:14px;
    overflow:hidden; background:{C['card']}; }}
.strat > div {{ padding:12px 14px; border-bottom:1px solid {C['border']}; font-size:0.86rem; line-height:1.5; color:#344054; }}
.strat .h {{ background:{C['bg']}; font-size:0.7rem; font-weight:700; letter-spacing:0.08em; text-transform:uppercase; color:{C['text_2']}; }}
.strat .a {{ font-weight:700; color:{C['text']}; }}
.strat .r {{ background:#F6FBFA; color:#0D5F59; }}
[data-testid="stPageLink"] a {{ border:1px solid {C['border']}; border-radius:10px; background:{C['card']}; padding:4px 10px; }}

/* Footer */
.foot {{ margin-top: 42px; padding: 18px 0 6px 0; border-top: 1px solid {C['border']};
    display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; font-size:0.78rem; color:{C['text_2']}; }}
.foot b {{ color:{C['text']}; }}
</style>
"""

# ---------------------------------------------------------------------------
# Ikon (SVG garis sederhana)
# ---------------------------------------------------------------------------
_ICON_PATHS = {
    "review": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "users": '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "star": '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
    "thumb": '<path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
    "pin": '<path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>',
    "home": '<path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>',
    "wave": '<path d="M2 12c2-3 4-3 6 0s4 3 6 0 4-3 6 0"/><path d="M2 18c2-3 4-3 6 0s4 3 6 0 4-3 6 0"/><path d="M12 2l3 6H9z"/>',
}


def icon(name: str, color: str = C["primary_2"], size: int = 16) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" '
            f'fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            f'{_ICON_PATHS[name]}</svg>')


# ---------------------------------------------------------------------------
# Komponen
# ---------------------------------------------------------------------------
def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def page_header(eyebrow: str, title: str, subtitle: str, chips: list[tuple[str, str]] | None = None):
    chip_html = ""
    if chips:
        chip_html = '<div class="chips">' + "".join(
            f'<span class="chip {cls}">{txt}</span>' for txt, cls in chips) + "</div>"
    st.markdown(f'<div class="pg-eyebrow">{eyebrow}</div><div class="pg-title">{title}</div>'
                f'<div class="pg-sub">{subtitle}</div>{chip_html}<div class="pg-divider"></div>',
                unsafe_allow_html=True)


def kpi(label: str, value: str, desc: str = "", ic: str = "star", delta: tuple[str, str] | None = None):
    d = f'<div class="kpi-delta {delta[1]}">{delta[0]}</div>' if delta else ""
    st.markdown(f'<div class="kpi"><div class="kpi-top"><div class="kpi-label">{label}</div>'
                f'<div class="kpi-icon">{icon(ic)}</div></div><div class="kpi-value">{value}</div>'
                f'{d}<div class="kpi-desc">{desc}</div></div>', unsafe_allow_html=True)


def section(title: str, caption: str = ""):
    cap = f'<div class="sec-cap">{caption}</div>' if caption else ""
    st.markdown(f'<div class="sec"><div class="sec-title">{title}</div>{cap}</div>', unsafe_allow_html=True)


def insight(kicker: str, title: str, body: str, kind: str = ""):
    st.markdown(f'<div class="insight {kind}"><div class="insight-k">{kicker}</div>'
                f'<div class="insight-t">{title}</div><div class="insight-b">{body}</div></div>',
                unsafe_allow_html=True)


def answer(kicker: str, question: str, bullets: list[str]):
    items = "".join(f"<li>{b}</li>" for b in bullets)
    st.markdown(f'<div class="answer"><div class="answer-k">{kicker}</div><div class="answer-q">{question}</div>'
                f'<ul>{items}</ul></div>', unsafe_allow_html=True)


def badge_row(items: list[tuple[str, str]]):
    st.markdown(" ".join(f'<span class="badge {k}">{t}</span>' for t, k in items), unsafe_allow_html=True)


def stat_tiles(pairs: list[tuple[str, str]]):
    st.markdown('<div class="stat-grid">' + "".join(
        f'<div class="stat"><div class="stat-l">{l}</div><div class="stat-v">{v}</div></div>' for l, v in pairs) + "</div>",
        unsafe_allow_html=True)


def card():
    return st.container(key=f"card-{uuid.uuid4().hex[:10]}")


def spacer(px: int = 14):
    st.markdown(f'<div style="height:{px}px"></div>', unsafe_allow_html=True)


def esc(s) -> str:
    return html.escape(str(s))


def footer():
    st.markdown(
        '<div class="foot"><div><b>Sumber data:</b> Dataset 2 — Tourism &amp; Attraction Rating '
        '(ulasan TripAdvisor untuk Bali, Malang, dan Yogyakarta; nilai telah di-encode oleh penyedia data).</div>'
        '<div>Dashboard dikembangkan untuk <b>Final Project Analisis Data Statistik B</b> · Tamara Ayu Sheika Hafida, '
        "Habnal'ula Ezman, Hasna Bekti Novitasari</div></div>",
        unsafe_allow_html=True)
