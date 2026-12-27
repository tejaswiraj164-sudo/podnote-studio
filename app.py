import re
import time
import streamlit as st
from pypdf import PdfReader
from sarvamai import SarvamAI

st.set_page_config(
    page_title="PodNote Studio",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- APP STATE ---
if "view" not in st.session_state:
    st.session_state["view"] = "landing"  # "landing" (UI 1) or "studio" (UI 2)
if "theme_mode" not in st.session_state:
    st.session_state["theme_mode"] = "Dark"
if "qa_history" not in st.session_state:
    st.session_state["qa_history"] = []
if "bot_messages" not in st.session_state:
    st.session_state["bot_messages"] = [
        {
            "role": "bot",
            "text": "Hey! I'm PodBot. Drop a book chapter or ask me for a quick analogy, mnemonic, or exam quiz!",
            "audio": None,
        }
    ]

def toggle_theme():
    st.session_state["theme_mode"] = (
        "Light" if st.session_state["theme_mode"] == "Dark" else "Dark"
    )

# --- TWO DISTINCT GRAPHICAL DESIGN SYSTEMS ---
# Dark  = "Midnight Studio" (Obsidian, Space Grotesk, Indigo/Pink Neon)
# Light = "Paper Atelier"   (Warm Parchment, Fraunces Editorial Serif, Terracotta/Sage)
THEMES = {
    "Dark": {
        "scheme": "dark",
        "font_display": "'Space Grotesk', sans-serif",
        "font_body": "'Inter', -apple-system, sans-serif",
        "bg": "#08090f",
        "bg_pattern": (
            "radial-gradient(ellipse 60% 42% at 14% 0%, rgba(99, 102, 241, 0.17), transparent),"
            "radial-gradient(ellipse 50% 38% at 88% 6%, rgba(236, 72, 153, 0.11), transparent)"
        ),
        "bg_size": "100% 100%, 100% 100%",
        "sidebar": "#0c0d15",
        "surface": "#12131d",
        "surface_2": "#1a1b28",
        "input": "#0d0e16",
        "text": "#f4f4f6",
        "text_body": "#d4d4dc",
        "muted": "#9ca3af",
        "placeholder": "#6b7280",
        "border": "#252738",
        "border_hover": "#3f4362",
        "accent": "#6366f1",
        "accent_2": "#ec4899",
        "accent_btn": "linear-gradient(135deg, #6366f1, #8b5cf6)",
        "accent_soft": "rgba(99, 102, 241, 0.14)",
        "accent_text": "#a5b4fc",
        "highlight_grad": "linear-gradient(90deg, #818cf8, #f472b6)",
        "b1_bg": "rgba(99, 102, 241, 0.13)",
        "b1_border": "rgba(129, 140, 248, 0.28)",
        "b1_stripe": "#6366f1",
        "b2_bg": "rgba(236, 72, 153, 0.11)",
        "b2_border": "rgba(244, 114, 182, 0.28)",
        "b2_stripe": "#ec4899",
        "success_bg": "rgba(16, 185, 129, 0.12)",
        "success_border": "rgba(16, 185, 129, 0.30)",
        "success_text": "#6ee7b7",
        "card_radius": "18px",
        "shadow": "0 14px 36px rgba(0, 0, 0, 0.45)",
        "logo_bg_1": "#6366f1",
        "logo_bg_2": "#a855f7",
        "bot_body": "#1e1b4b",
        "bot_stroke": "#818cf8",
        "bot_glow": "0 8px 24px rgba(99, 102, 241, 0.45)",
        "bot_eye": "#38bdf8",
        "preview_label": "LIVE STUDIO PREVIEW • HINGLISH",
    },
    "Light": {
        "scheme": "light",
        "font_display": "'Fraunces', Georgia, serif",
        "font_body": "'Plus Jakarta Sans', -apple-system, sans-serif",
        "bg": "#faf6f0",
        "bg_pattern": (
            "radial-gradient(ellipse 65% 45% at 10% 0%, rgba(217, 119, 6, 0.10), transparent),"
            "radial-gradient(ellipse 55% 40% at 92% 8%, rgba(15, 118, 110, 0.08), transparent),"
            "radial-gradient(rgba(120, 96, 74, 0.13) 1px, transparent 1px)"
        ),
        "bg_size": "100% 100%, 100% 100%, 24px 24px",
        "sidebar": "#f3ece1",
        "surface": "#fffdf9",
        "surface_2": "#f5efe6",
        "input": "#fffdf9",
        "text": "#1f1a17",
        "text_body": "#443c36",
        "muted": "#72655b",
        "placeholder": "#9c8f84",
        "border": "#e4d8c8",
        "border_hover": "#c7b6a1",
        "accent": "#c2410c",
        "accent_2": "#0f766e",
        "accent_btn": "linear-gradient(135deg, #c2410c, #ea580c)",
        "accent_soft": "#ffedd5",
        "accent_text": "#9a3412",
        "highlight_grad": "linear-gradient(90deg, #c2410c, #0f766e)",
        "b1_bg": "#fff7ed",
        "b1_border": "#fed7aa",
        "b1_stripe": "#c2410c",
        "b2_bg": "#f0fdfa",
        "b2_border": "#99f6e4",
        "b2_stripe": "#0f766e",
        "success_bg": "#ecfdf5",
        "success_border": "#a7f3d0",
        "success_text": "#065f46",
        "card_radius": "22px",
        "shadow": "0 3px 0 #e4d8c8, 0 10px 26px rgba(31, 26, 23, 0.06)",
        "logo_bg_1": "#c2410c",
        "logo_bg_2": "#d97706",
        "bot_body": "#fffdf9",
        "bot_stroke": "#c2410c",
        "bot_glow": "0 4px 0 #e4d8c8, 0 10px 22px rgba(194, 65, 12, 0.22)",
        "bot_eye": "#0f766e",
        "preview_label": "PAPER ATELIER • AUDIO BOOK CLUB",
    },
}

T = THEMES[st.session_state["theme_mode"]]
IS_DARK = st.session_state["theme_mode"] == "Dark"
IS_LANDING = st.session_state["view"] == "landing"

# --- CUSTOM DUAL-THEME SVG BRAND LOGO ---
BRAND_SVG = f"""
<svg width="36" height="36" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="pnGrad" x1="0" y1="0" x2="36" y2="36" gradientUnits="userSpaceOnUse">
      <stop stop-color="{T['logo_bg_1']}"/>
      <stop offset="1" stop-color="{T['logo_bg_2']}"/>
    </linearGradient>
  </defs>
  <rect width="36" height="36" rx="11" fill="url(#pnGrad)"/>
  <rect x="9" y="15" width="3" height="8" rx="1.5" fill="#FFFFFF" opacity="0.85"/>
  <rect x="14" y="10" width="3" height="16" rx="1.5" fill="#FFFFFF"/>
  <rect x="19" y="13" width="3" height="11" rx="1.5" fill="#FFFFFF" opacity="0.92"/>
  <rect x="24" y="16" width="3" height="6" rx="1.5" fill="#FFFFFF" opacity="0.8"/>
</svg>
"""

sidebar_hide_css = (
    """
    section[data-testid="stSidebar"],
    [data-testid="collapsedControl"],
    [data-testid="stSidebarCollapsedControl"] {
        display: none !important;
    }
    """
    if IS_LANDING
    else ""
)

# --- INJECT COMPLETE THEME-SAFE CSS ---
st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700;9..144,800&family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@600;700&display=swap');

:root, html, body, .stApp {{
    color-scheme: {T["scheme"]} !important;
    font-family: {T["font_body"]} !important;
}}

.stDeployButton, footer, #MainMenu {{ visibility: hidden !important; }}

/* FIX TOP-RIGHT STREAMLIT TOOLBAR & SIDEBAR COLLAPSE ICONS IN BOTH MODES */
header[data-testid="stHeader"] {{
    background: transparent !important;
}}
header[data-testid="stHeader"] button,
header[data-testid="stHeader"] a,
header[data-testid="stHeader"] span,
[data-testid="stToolbar"] button,
[data-testid="stToolbar"] a,
[data-testid="stToolbar"] span,
[data-testid="stSidebarCollapseButton"] button,
[data-testid="collapsedControl"] button {{
    color: {T["text"]} !important;
}}
header[data-testid="stHeader"] svg,
[data-testid="stToolbar"] svg,
[data-testid="stSidebarCollapseButton"] svg,
[data-testid="collapsedControl"] svg {{
    color: {T["text"]} !important;
}}

.stApp, [data-testid="stAppViewContainer"] {{
    background-color: {T["bg"]} !important;
    background-image: {T["bg_pattern"]} !important;
    background-size: {T["bg_size"]} !important;
    color: {T["text"]} !important;
}}

.block-container {{
    padding-top: 1.5rem !important;
    padding-bottom: 5rem !important;
    max-width: 1220px !important;
}}

{sidebar_hide_css}

/* SIDEBAR */
section[data-testid="stSidebar"],
section[data-testid="stSidebar"] > div {{
    background-color: {T["sidebar"]} !important;
    border-right: 1px solid {T["border"]} !important;
}}
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] h4,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] span {{
    color: {T["text"]} !important;
}}

/* TYPOGRAPHY */
.stApp h1, .stApp h2, .stApp h3, .stApp h4 {{
    font-family: {T["font_display"]} !important;
    color: {T["text"]} !important;
    letter-spacing: -0.025em !important;
}}
.stApp p, .stApp li {{
    color: {T["text_body"]} !important;
}}
[data-testid="stWidgetLabel"] p {{
    color: {T["text"]} !important;
    font-weight: 600 !important;
    font-size: 0.86rem !important;
}}
[data-testid="stCaptionContainer"] p, .stCaption {{
    color: {T["muted"]} !important;
}}

/* BORDERED CONTAINERS -> DESIGNER CARDS */
[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: {T["surface"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: {T["card_radius"]} !important;
    padding: 18px 20px !important;
    box-shadow: {T["shadow"]} !important;
}}

/* FORCE-OVERRIDE TEXT INPUTS, PASSWORD WRAPPERS & TEXTAREAS IN LIGHT MODE */
[data-testid="stTextInput"] div[data-baseweb="input"],
[data-testid="stTextInput"] div[data-baseweb="base-input"],
[data-testid="stTextArea"] div[data-baseweb="textarea"],
[data-testid="stTextArea"] div[data-baseweb="base-input"] {{
    background-color: {T["input"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 12px !important;
    box-shadow: none !important;
}}
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {{
    background-color: transparent !important;
    color: {T["text"]} !important;
    -webkit-text-fill-color: {T["text"]} !important;
    caret-color: {T["accent"]} !important;
}}
[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder {{
    color: {T["placeholder"]} !important;
    -webkit-text-fill-color: {T["placeholder"]} !important;
    opacity: 1 !important;
}}
[data-testid="stTextInput"] div[data-baseweb="input"]:focus-within,
[data-testid="stTextArea"] div[data-baseweb="textarea"]:focus-within {{
    border-color: {T["accent"]} !important;
    box-shadow: 0 0 0 3px {T["accent_soft"]} !important;
}}
/* Password eye toggle button */
[data-testid="stTextInput"] button {{
    background-color: transparent !important;
    color: {T["muted"]} !important;
    border: none !important;
}}
[data-testid="stTextInput"] button svg {{
    fill: {T["muted"]} !important;
    color: {T["muted"]} !important;
}}

/* FORCE-OVERRIDE SELECTBOX & DROPDOWN MENUS IN BOTH MODES */
[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
[data-testid="stSelectbox"] div[data-baseweb="select"] > div > div {{
    background-color: {T["input"]} !important;
    color: {T["text"]} !important;
    border-color: {T["border"]} !important;
    border-radius: 12px !important;
}}
[data-testid="stSelectbox"] div[data-baseweb="select"] span,
[data-testid="stSelectbox"] div[data-baseweb="select"] div,
[data-testid="stSelectbox"] div[data-baseweb="select"] svg {{
    color: {T["text"]} !important;
    fill: {T["text"]} !important;
}}
div[data-baseweb="popover"],
div[data-baseweb="popover"] > div,
ul[data-baseweb="menu"] {{
    background-color: {T["surface"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 14px !important;
    color: {T["text"]} !important;
}}
ul[data-baseweb="menu"] li,
li[role="option"] {{
    background-color: {T["surface"]} !important;
    color: {T["text"]} !important;
}}
ul[data-baseweb="menu"] li:hover,
li[role="option"]:hover,
li[aria-selected="true"] {{
    background-color: {T["surface_2"]} !important;
    color: {T["text"]} !important;
}}

/* POPOVER (PODBOT PANEL) */
[data-testid="stPopoverBody"] {{
    background-color: {T["surface"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 18px !important;
    color: {T["text"]} !important;
    box-shadow: {T["shadow"]} !important;
}}
[data-testid="stPopover"] > button {{
    background-color: {T["surface"]} !important;
    color: {T["text"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
}}
[data-testid="stPopover"] > button p {{
    color: {T["text"]} !important;
}}
[data-testid="stPopover"] > button:hover {{
    border-color: {T["accent"]} !important;
    background-color: {T["surface_2"]} !important;
}}

/* SLIDER ACCENT */
div[data-testid="stSlider"] [role="slider"] {{
    background-color: {T["accent"]} !important;
    border: 2px solid #ffffff !important;
}}
div[data-testid="stSlider"] [data-testid="stThumbValue"] {{
    color: {T["accent"]} !important;
    font-weight: 700 !important;
}}

/* FILE UPLOADER & AUDIO INPUT */
[data-testid="stFileUploaderDropzone"] {{
    background-color: {T["surface_2"]} !important;
    border: 1.5px dashed {T["border_hover"]} !important;
    border-radius: 14px !important;
}}
[data-testid="stFileUploaderDropzone"] * {{
    color: {T["text_body"]} !important;
}}
[data-testid="stFileUploaderDropzone"] button {{
    background-color: {T["surface"]} !important;
    color: {T["text"]} !important;
    border: 1px solid {T["border_hover"]} !important;
    border-radius: 10px !important;
}}

/* BUTTONS */
div.stButton > button[kind="primary"] {{
    background: {T["accent_btn"]} !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
    padding: 0.52rem 1rem !important;
    transition: all 0.18s ease !important;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.16) !important;
}}
div.stButton > button[kind="primary"] p,
div.stButton > button[kind="primary"] span {{
    color: #ffffff !important;
}}
div.stButton > button[kind="primary"]:hover {{
    filter: brightness(1.07);
    transform: translateY(-1px);
}}

div.stButton > button[kind="secondary"],
div.stDownloadButton > button {{
    background-color: {T["surface"]} !important;
    color: {T["text"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
    padding: 0.5rem 0.9rem !important;
    transition: all 0.16s ease !important;
}}
div.stButton > button[kind="secondary"] p,
div.stDownloadButton > button p {{
    color: {T["text"]} !important;
}}
div.stButton > button[kind="secondary"]:hover,
div.stDownloadButton > button:hover {{
    background-color: {T["surface_2"]} !important;
    border-color: {T["accent"]} !important;
}}

/* ROUNDED PILL TABS */
.stTabs [data-baseweb="tab-list"] {{
    background-color: {T["surface_2"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 14px !important;
    padding: 5px !important;
    gap: 6px !important;
    margin-bottom: 14px !important;
}}
.stTabs [data-baseweb="tab"] {{
    background-color: transparent !important;
    border-radius: 10px !important;
    padding: 8px 16px !important;
    border: none !important;
}}
.stTabs [data-baseweb="tab"] p {{
    color: {T["muted"]} !important;
    font-weight: 600 !important;
    font-size: 0.87rem !important;
}}
.stTabs [aria-selected="true"] {{
    background-color: {T["surface"]} !important;
    border: 1px solid {T["border"]} !important;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.07) !important;
}}
.stTabs [aria-selected="true"] p {{
    color: {T["text"]} !important;
}}
.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {{
    display: none !important;
}}

/* EXPANDERS & METRICS */
[data-testid="stExpander"] {{
    background-color: {T["surface"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 14px !important;
}}
[data-testid="stExpander"] summary p,
[data-testid="stExpander"] summary svg {{
    color: {T["text"]} !important;
}}
[data-testid="stMetric"] {{
    background-color: {T["surface_2"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 14px !important;
    padding: 14px 16px !important;
}}
[data-testid="stMetricLabel"] p {{ color: {T["muted"]} !important; }}
[data-testid="stMetricValue"] div {{ color: {T["text"]} !important; }}
hr {{ border-color: {T["border"]} !important; }}

/* --- BRAND & LANDING GRAPHICS --- */
.brand-row {{
    display: flex;
    align-items: center;
    gap: 11px;
}}
.brand-name {{
    font-family: {T["font_display"]};
    font-size: 1.18rem;
    font-weight: 800;
    color: {T["text"]};
    letter-spacing: -0.025em;
}}
.brand-badge {{
    font-size: 0.72rem;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 999px;
    background: {T["accent_soft"]};
    color: {T["accent_text"]};
    border: 1px solid {T["border"]};
}}

.hero-kicker {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-size: 0.78rem;
    font-weight: 700;
    color: {T["accent_text"]};
    background: {T["accent_soft"]};
    border: 1px solid {T["border"]};
    padding: 5px 14px;
    border-radius: 999px;
    margin-bottom: 18px;
}}
.pulse-dot {{
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: {T["accent_2"]};
    box-shadow: 0 0 8px {T["accent_2"]};
    display: inline-block;
}}
.landing-h1 {{
    font-family: {T["font_display"]};
    font-size: 3.25rem;
    font-weight: 800;
    line-height: 1.08;
    letter-spacing: -0.03em;
    color: {T["text"]};
    margin: 0 0 16px 0;
}}
.landing-h1 span {{
    background: {T["highlight_grad"]};
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}}
.landing-sub {{
    font-size: 1.04rem;
    line-height: 1.62;
    color: {T["muted"]};
    margin-bottom: 24px;
    max-width: 540px;
}}

/* HERO PREVIEW SHELL (ADAPTS GRAPHICALLY PER THEME) */
.preview-shell {{
    position: relative;
    background: {T["surface"]};
    border: 1px solid {T["border"]};
    border-radius: {T["card_radius"]};
    padding: 22px 24px;
    box-shadow: {T["shadow"]};
    overflow: hidden;
}}
.preview-ribbon {{
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 4px;
    background: {T["highlight_grad"]};
}}
.preview-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 13px;
    margin-bottom: 14px;
    border-bottom: 1px solid {T["border"]};
    font-size: 0.76rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    color: {T["muted"]};
}}
.eq-mini {{
    display: inline-flex;
    align-items: flex-end;
    gap: 3px;
    height: 16px;
}}
.eq-mini span {{
    width: 3px;
    border-radius: 3px;
    background: {T["accent"]};
    animation: eqb 1.1s ease-in-out infinite;
}}
.eq-mini span:nth-child(1) {{ height: 7px; animation-delay: 0s; }}
.eq-mini span:nth-child(2) {{ height: 15px; animation-delay: 0.15s; }}
.eq-mini span:nth-child(3) {{ height: 10px; animation-delay: 0.3s; }}
.eq-mini span:nth-child(4) {{ height: 16px; animation-delay: 0.45s; }}
@keyframes eqb {{
    0%, 100% {{ transform: scaleY(0.45); }}
    50% {{ transform: scaleY(1); }}
}}

/* LANGUAGE STRIP */
.lang-strip {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    background: {T["surface"]};
    border: 1px solid {T["border"]};
    border-radius: {T["card_radius"]};
    padding: 14px 22px;
    margin: 28px 0 38px 0;
    box-shadow: {T["shadow"]};
}}
.lang-strip-lbl {{
    font-size: 0.82rem;
    font-weight: 700;
    color: {T["muted"]};
}}
.lang-scripts {{
    display: flex;
    flex-wrap: wrap;
    gap: 14px;
    font-size: 0.88rem;
    font-weight: 600;
    color: {T["text"]};
}}

/* SECTION CARDS */
.sec-kicker {{
    font-size: 0.76rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    color: {T["accent_text"]};
    margin-bottom: 6px;
}}
.sec-title {{
    font-family: {T["font_display"]};
    font-size: 1.75rem;
    font-weight: 800;
    color: {T["text"]};
    letter-spacing: -0.025em;
    margin: 0 0 18px 0;
}}
.card-grid-3 {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
    gap: 16px;
    margin-bottom: 38px;
}}
.card-grid-4 {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(215px, 1fr));
    gap: 14px;
    margin-bottom: 24px;
}}
.clean-card {{
    background: {T["surface"]};
    border: 1px solid {T["border"]};
    border-radius: {T["card_radius"]};
    padding: 20px 22px;
    box-shadow: {T["shadow"]};
}}
.card-icon {{
    width: 40px;
    height: 40px;
    border-radius: 12px;
    background: {T["accent_soft"]};
    border: 1px solid {T["border"]};
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 1.15rem;
    margin-bottom: 12px;
}}
.card-title {{
    font-family: {T["font_display"]};
    font-size: 1.04rem;
    font-weight: 700;
    color: {T["text"]};
    margin-bottom: 6px;
}}
.card-desc {{
    font-size: 0.86rem;
    line-height: 1.55;
    color: {T["muted"]};
}}

/* BUBBLES & STATUS CHIPS */
.bubble-1 {{
    background: {T["b1_bg"]};
    border: 1px solid {T["b1_border"]};
    border-left: 3.5px solid {T["b1_stripe"]};
    padding: 10px 14px;
    border-radius: 6px 14px 14px 6px;
    margin-bottom: 9px;
    color: {T["text"]};
    font-size: 0.9rem;
    line-height: 1.48;
}}
.bubble-2 {{
    background: {T["b2_bg"]};
    border: 1px solid {T["b2_border"]};
    border-left: 3.5px solid {T["b2_stripe"]};
    padding: 10px 14px;
    border-radius: 6px 14px 14px 6px;
    margin-bottom: 9px;
    color: {T["text"]};
    font-size: 0.9rem;
    line-height: 1.48;
}}
.host-tag {{
    font-size: 0.69rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: {T["muted"]};
    margin-bottom: 3px;
}}
.status-chip {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: {T["success_bg"]};
    border: 1px solid {T["success_border"]};
    color: {T["success_text"]};
    font-size: 0.76rem;
    font-weight: 700;
    padding: 5px 11px;
    border-radius: 999px;
}}
.empty-box {{
    text-align: center;
    padding: 46px 24px;
    border: 1.5px dashed {T["border_hover"]};
    border-radius: 16px;
    background: {T["surface_2"]};
}}
.empty-box h4 {{ margin: 10px 0 6px 0; color: {T["text"]}; }}
.empty-box p {{ margin: 0; color: {T["muted"]}; font-size: 0.9rem; }}

/* FLOATING ANIMATED PODBOT MASCOT (ABOVE MANAGE APP BUTTON) */
.podbot-float {{
    position: fixed;
    bottom: 62px;
    right: 22px;
    z-index: 999;
    display: flex;
    align-items: center;
    gap: 10px;
    pointer-events: none;
}}
.podbot-tip {{
    background: {T["surface"]};
    color: {T["text"]};
    border: 1px solid {T["border"]};
    border-radius: 14px;
    padding: 7px 12px;
    font-size: 0.76rem;
    font-weight: 600;
    box-shadow: {T["shadow"]};
    animation: tipfade 5s ease-in-out infinite;
}}
.podbot-avatar {{
    width: 52px;
    height: 52px;
    border-radius: 18px;
    background: {T["bot_body"]};
    border: 2px solid {T["bot_stroke"]};
    box-shadow: {T["bot_glow"]};
    display: flex;
    align-items: center;
    justify-content: center;
    animation: podfloat 3s ease-in-out infinite;
}}
@keyframes podfloat {{
    0%, 100% {{ transform: translateY(0px); }}
    50% {{ transform: translateY(-7px); }}
}}
@keyframes tipfade {{
    0%, 100% {{ opacity: 0.92; }}
    50% {{ opacity: 1; }}
}}
</style>
""",
    unsafe_allow_html=True,
)

# --- RENDER FLOATING ANIMATED PODBOT MASCOT ---
st.markdown(
    f"""
<div class="podbot-float">
    <div class="podbot-tip">🤖 PodBot Ready • Use top-bar PodBot</div>
    <div class="podbot-avatar">
        <svg width="32" height="32" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
            <line x1="16" y1="3" x2="16" y2="7" stroke="{T['bot_stroke']}" stroke-width="2.2" stroke-linecap="round"/>
            <circle cx="16" cy="3" r="2" fill="{T['bot_eye']}"/>
            <rect x="6" y="8" width="20" height="16" rx="6" stroke="{T['bot_stroke']}" stroke-width="2.2"/>
            <circle cx="12.5" cy="15.5" r="2.1" fill="{T['bot_eye']}"/>
            <circle cx="19.5" cy="15.5" r="2.1" fill="{T['bot_eye']}"/>
            <path d="M12.5 20C13.6 21.2 18.4 21.2 19.5 20" stroke="{T['bot_stroke']}" stroke-width="1.8" stroke-linecap="round"/>
            <rect x="3" y="13" width="2.5" height="6" rx="1.2" fill="{T['bot_stroke']}"/>
            <rect x="26.5" y="13" width="2.5" height="6" rx="1.2" fill="{T['bot_stroke']}"/>
        </svg>
    </div>
</div>
""",
    unsafe_allow_html=True,
)

# --- PRESETS & DATA ---
LANG_PRESETS = {
    "English Banter (Shubh & Aparna)": (
        "shubh_enhi_companion", "aparna_en_companion", "en-IN", "Shubh", "Aparna",
        "super casual, energetic Indian English with natural reactions like 'Wait...', 'Seriously?!', 'Ohhh!'"
    ),
    "Hinglish Podcast (Shubh & Ishita)": (
        "shubh_enhi_companion", "ishita_enhi_companion", "hi-IN", "Shubh", "Ishita",
        "natural Hinglish friend chat. Write ALL Hindi words in Devanagari script and English technical words in English script. Use natural reactions like 'अरे वाह!', 'Wait...'"
    ),
    "Hindi Studio (Mohit & Ritu)": (
        "mohit_hi_conversational", "ritu_hi_conversation", "hi-IN", "Mohit", "Ritu",
        "warm, lively conversational Hindi in Devanagari script"
    ),
}

TRANSLATE_LANGS = {
    "Hindi (हिन्दी)": "hi-IN",
    "Odia (ଓଡ଼ିଆ)": "od-IN",
    "Bengali (বাংলা)": "bn-IN",
    "Tamil (தமிழ்)": "ta-IN",
    "Telugu (తెలుగు)": "te-IN",
    "Marathi (मराठी)": "mr-IN",
    "Kannada (ಕನ್ನಡ)": "kn-IN",
    "Malayalam (മലയാളം)": "ml-IN",
    "Gujarati (ગુજરાતી)": "gu-IN",
    "Punjabi (ਪੰਜਾਬੀ)": "pa-IN",
}

SAMPLES = {
    "📖 Book Chapter": "In Atomic Habits, James Clear argues that real change comes from the compound effect of tiny one percent daily improvements rather than massive overnight transformations. Habits follow a four-step loop: cue, craving, response, and reward. To build a good habit, make it obvious, attractive, easy, and satisfying. Instead of focusing only on goals, focus on identity—every small action is a vote for the type of person you wish to become.",
    "⚡ Engineering": "Cryogenic Air Separation Units (ASUs) separate atmospheric air into pure oxygen, nitrogen, and argon using fractional distillation at extremely low temperatures around minus 185 degrees Celsius. First, air is compressed and purified to remove moisture and carbon dioxide so they do not freeze inside the heat exchangers. Then, the air is cooled until it liquefies and fed into a double distillation column, where nitrogen boils off at the top and liquid oxygen collects at the bottom.",
    "📜 History / UPSC": "The Maurya Empire, founded by Chandragupta Maurya in 322 BCE with the guidance of Chanakya, was the first pan-Indian empire. Its most famous ruler, Ashoka the Great, expanded the empire to its peak before the Kalinga War in 261 BCE transformed him. Shocked by the massive loss of life, Ashoka embraced Buddhism and spread the policy of Dhamma through rock and pillar edicts across the subcontinent.",
}

VALID_TAGS = {
    "<happy>", "</happy>", "<sad>", "</sad>", "<angry>", "</angry>",
    "<fear>", "</fear>", "<confused>", "</confused>", "<whisper>", "</whisper>",
    "<shout>", "</shout>", "[LAUGH]", "[SIGH]", "[CRY]", "[COUGH]",
}

def get_secret_key():
    try:
        return st.secrets.get("SARVAM_API_KEY", "")
    except Exception:
        return ""

def clean_line(text):
    text = re.sub(r'\*\*|\*|__|_', '', text)
    text = re.sub(r'\([^)]*\)', '', text)
    def keep_valid(match):
        return match.group(0) if match.group(0) in VALID_TAGS else ""
    text = re.sub(r'<[^>]+>|\[[^\]]+\]', keep_valid, text)
    return re.sub(r'\s+', ' ', text).strip()[:420]

def generate_script_and_revision(client, notes_text, lang_desc, vibe):
    prompt = f"""You are a podcast producer and study coach. Based on the notes below, output TWO sections using the exact markers ---SCRIPT--- and ---REVISION---.

Under ---SCRIPT---:
Write a punchy, natural 2-host podcast (8 short turns).
Vibe: {vibe}. Language: {lang_desc}.
Rules:
1. Format EVERY line as: HOST1: <text> or HOST2: <text>
2. Keep EVERY turn to 1 short spoken sentence (under 150 characters).
3. Start turns with natural human reactions ("Wait...", "No way!", "Actually...", "Ohhh, so..."). Use "..." for pauses and "!" for energy. Spell out all numbers in words.
4. Put <happy>, <confused>, or <whisper> at the start of 3-4 lines, and drop [LAUGH] or [SIGH] naturally inside 2 lines. Never close sound tags. No markdown or parentheses.

Under ---REVISION---:
Write 3 crisp bullet-point key takeaways and 2 rapid-fire quiz questions (with short answers) in English.

Notes:
{notes_text[:3000]}"""

    resp = client.chat.completions(
        model="sarvam-105b-conversations",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.75,
    )
    raw = resp.choices[0].message.content.strip()
    if "---REVISION---" in raw:
        script_part, rev_part = raw.split("---REVISION---", 1)
    else:
        script_part, rev_part = raw, ""
    script_part = script_part.replace("---SCRIPT---", "").strip()
    return script_part, rev_part.strip()

def generate_host_qa(client, notes_text, question, lang_desc):
    prompt = f"""A listener just interrupted your 2-host podcast with a question.
Write a crisp 2-turn spoken reply (HOST1 answers directly, HOST2 adds a quick relatable analogy or takeaway).
Language: {lang_desc}.
Rules:
1. Format EXACTLY as:
HOST1: <1 short spoken sentence under 160 chars>
HOST2: <1 short spoken sentence under 160 chars>
2. Spell out numbers in words. Optional: start one line with <happy>. No markdown or parentheses.

Source notes:
{notes_text[:2000]}

Listener question: {question}"""

    resp = client.chat.completions(
        model="sarvam-105b-conversations",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
    )
    return resp.choices[0].message.content.strip()

def ask_podbot(client, user_msg, context_notes):
    sys_msg = (
        "You are PodBot, a sharp, friendly Indian AI study companion inside PodNote Studio. "
        "Keep answers concise (2-3 crisp sentences), practical, and easy to remember. "
        "If study notes are provided, ground your answer in them."
    )
    content = user_msg
    if context_notes:
        content = f"Current study notes:\n{context_notes[:1800]}\n\nStudent asks: {user_msg}"
    resp = client.chat.completions(
        model="sarvam-105b-conversations",
        messages=[
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": content},
        ],
        temperature=0.7,
    )
    return resp.choices[0].message.content.strip()

def record_single_turn(client, voice, text_line, lang_code, pace_val):
    t0 = time.time()
    buf = bytearray()
    for chunk in client.text_to_speech.convert_stream(
        text=text_line,
        language_code=lang_code,
        model="bulbul:v4-pro",
        speaker=voice,
        pace=pace_val,
        speech_sample_rate=24000,
    ):
        buf.extend(chunk)
    return bytes(buf), round(time.time() - t0, 2)

def render_podbot_popover(active_api_key, voice_speaker="shubh_enhi_companion", lang_code="en-IN"):
    """Interactive PodBot Companion accessible from top bar."""
    container = st.popover("🤖 PodBot", use_container_width=True) if hasattr(st, "popover") else st.expander("🤖 PodBot")
    with container:
        st.markdown("**🤖 PodBot Study Companion**")
        st.caption("Powered by Sarvam 105B + Bulbul Voice + Saaras STT")
        for msg in st.session_state["bot_messages"][-4:]:
            css = "bubble-1" if msg["role"] == "bot" else "bubble-2"
            lbl = "PodBot" if msg["role"] == "bot" else "You"
            st.markdown(f'<div class="{css}"><div class="host-tag">{lbl}</div>{msg["text"]}</div>', unsafe_allow_html=True)
            if msg.get("audio"):
                st.audio(msg["audio"], format="audio/mp3")

        speak_back = st.checkbox("🔊 Speak reply aloud (Bulbul)", value=True, key=f"bot_tts_{st.session_state['view']}")
        bot_q = st.text_input("Ask PodBot anything...", placeholder="e.g., Give me a 1-line mnemonic...", key=f"bot_in_{st.session_state['view']}", label_visibility="collapsed")
        b_c1, b_c2 = st.columns([2, 1])
        if b_c1.button("Send to PodBot", type="primary", key=f"bot_send_{st.session_state['view']}", use_container_width=True):
            if not active_api_key:
                st.error("Connect your Sarvam API key in Studio Settings first.")
            elif bot_q.strip():
                client = SarvamAI(api_subscription_key=active_api_key, timeout=90)
                st.session_state["bot_messages"].append({"role": "user", "text": bot_q.strip(), "audio": None})
                with st.spinner("PodBot is thinking..."):
                    try:
                        reply = ask_podbot(client, bot_q.strip(), st.session_state.get("source_notes", st.session_state.get("sample_text", "")))
                        audio_out = None
                        if speak_back:
                            audio_out, _ = record_single_turn(client, voice_speaker, clean_line(reply), lang_code, 1.05)
                        st.session_state["bot_messages"].append({"role": "bot", "text": reply, "audio": audio_out})
                        st.rerun()
                    except Exception as e:
                        st.error(f"PodBot error: {e}")
        if b_c2.button("Clear", key=f"bot_clr_{st.session_state['view']}", use_container_width=True):
            st.session_state["bot_messages"] = st.session_state["bot_messages"][:1]
            st.rerun()


# ==============================================================================
# UI 1: DESIGNER LANDING PAGE (MIDNIGHT STUDIO vs. PAPER ATELIER)
# ==============================================================================
if IS_LANDING:
    nav_l, nav_sp, nav_bot, nav_theme, nav_cta = st.columns([3.3, 3.0, 1.4, 1.5, 1.8], vertical_alignment="center")
    with nav_l:
        st.markdown(
            f"""
            <div class="brand-row">
                {BRAND_SVG}
                <span class="brand-name">PodNote Studio</span>
                <span class="brand-badge">Sarvam AI</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with nav_bot:
        render_podbot_popover(get_secret_key())
    with nav_theme:
        mode_lbl = "☀️ Paper Light" if IS_DARK else "🌙 Studio Dark"
        st.button(mode_lbl, key="nav_theme_landing", on_click=toggle_theme, use_container_width=True)
    with nav_cta:
        if st.button("Open Studio →", key="nav_launch", type="primary", use_container_width=True):
            st.session_state["view"] = "studio"
            st.rerun()

    st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)

    # Hero Split Layout
    hero_l, hero_r = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    with hero_l:
        kicker_txt = (
            "NotebookLM for India • 5 Sarvam AI Capabilities"
            if IS_DARK
            else "Paper Atelier Edition • Indian Audio Book Club"
        )
        st.markdown(
            f"""
            <div class="hero-kicker"><span class="pulse-dot"></span> {kicker_txt}</div>
            <div class="landing-h1">Listen, understand, and remember in <span>your own language.</span></div>
            <div class="landing-sub">Turn dense book chapters, lecture PDFs, and live voice memos into expressive 2-host podcasts, interactive voice Q&A, and 1-click revision cards across English and 10 Indian languages.</div>
            """,
            unsafe_allow_html=True,
        )
        cta1, cta2, _ = st.columns([1.15, 1.25, 0.9])
        if cta1.button("🚀 Launch Studio →", key="hero_launch", type="primary", use_container_width=True):
            st.session_state["view"] = "studio"
            st.rerun()
        if cta2.button("📖 Try Book Sample", key="hero_sample", use_container_width=True):
            st.session_state["sample_text"] = SAMPLES["📖 Book Chapter"]
            st.session_state["view"] = "studio"
            st.rerun()

    with hero_r:
        st.markdown(
            f"""
            <div class="preview-shell">
                <div class="preview-ribbon"></div>
                <div class="preview-top">
                    <span>🎧 {T["preview_label"]}</span>
                    <span class="eq-mini"><span></span><span></span><span></span><span></span></span>
                </div>
                <div class="bubble-1">
                    <div class="host-tag">Shubh • Host 1</div>
                    Wait... you're telling me just a one percent improvement every day makes you thirty-seven times better in a year?!
                </div>
                <div class="bubble-2">
                    <div class="host-tag">Ishita • Host 2</div>
                    Exactly! अरे वाह, James Clear calls it the compound effect—focus on tiny systems, not overnight motivation.
                </div>
                <div class="bubble-1">
                    <div class="host-tag">PodBot • Instant Memory Hook</div>
                    Remember the 4-step habit loop with <b>C-C-R-R</b>: Cue, Craving, Response, Reward!
                </div>
                <div style="display:flex; justify-content:space-between; align-items:center; margin-top:14px; padding-top:12px; border-top:1px solid {T['border']}; font-size:0.78rem; color:{T['muted']};">
                    <span>24kHz Studio MP3 • AI-Generated Voice</span>
                    <span>Per-line Retake ✓</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # 11-Language Native Script Strip
    st.markdown(
        """
        <div class="lang-strip">
            <span class="lang-strip-lbl">Supported across English + 10 Indian languages</span>
            <div class="lang-scripts">
                <span>English</span><span>हिन्दी</span><span>ଓଡ଼ିଆ</span><span>বাংলা</span>
                <span>தமிழ்</span><span>తెలుగు</span><span>मराठी</span><span>ಕನ್ನಡ</span>
                <span>മലയാളം</span><span>ગુજરાતી</span><span>ਪੰਜਾਬੀ</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 3-Column Workflow
    st.markdown(
        """
        <div class="sec-kicker">Workflow</div>
        <div class="sec-title">One calm studio for reading, listening, and retention</div>
        <div class="card-grid-3">
            <div class="clean-card">
                <div class="card-icon">📄</div>
                <div class="card-title">1. Bring books, PDFs, or live voice</div>
                <div class="card-desc">Paste chapters, parse PDFs, upload voice notes, or dictate straight into your mic with Sarvam Saaras STT.</div>
            </div>
            <div class="clean-card">
                <div class="card-icon">🎧</div>
                <div class="card-title">2. Record expressive 2-host banter</div>
                <div class="card-desc">Stream natural English, Hinglish, or Hindi episodes with emotion cues, reactions, and per-line studio retakes.</div>
            </div>
            <div class="clean-card">
                <div class="card-icon">🤖</div>
                <div class="card-title">3. Ask PodBot & revise in 10 languages</div>
                <div class="card-desc">Interrupt hosts with voice Q&A, chat with PodBot anywhere, and translate revision cards via Mayura & Sarvam Translate.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Under the Hood: Sarvam AI Stack
    st.markdown(
        """
        <div class="sec-kicker">Under the hood</div>
        <div class="sec-title">Sarvam AI models powering PodNote Studio</div>
        <div class="card-grid-4">
            <div class="clean-card">
                <div class="card-title">🧠 Sarvam 105B</div>
                <div class="card-desc">Drives 2-host podcast scripts, Quick Revision Cards, Ask-the-Hosts replies, and PodBot study coaching.</div>
            </div>
            <div class="clean-card">
                <div class="card-title">🎧 Bulbul v4 Pro</div>
                <div class="card-desc">Streams 24kHz expressive multi-speaker Indian audio with emotion tags, retakes, and spoken PodBot replies.</div>
            </div>
            <div class="clean-card">
                <div class="card-title">🎙️ Saaras v4</div>
                <div class="card-desc">Transcribes uploaded voice memos and live browser microphone dictation directly into study notes.</div>
            </div>
            <div class="clean-card">
                <div class="card-title">🌐 Mayura & Sarvam Translate</div>
                <div class="card-desc">Switch between casual modern-colloquial and formal academic translations across 10 Indian languages.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.stop()


# ==============================================================================
# UI 2: CLEAN TABBED STUDIO WORKSPACE
# ==============================================================================
with st.sidebar:
    st.markdown("### ⚙️ Studio Settings")
    secret_key = get_secret_key()

    if secret_key:
        st.markdown('<span class="status-chip">● Studio API Connected</span>', unsafe_allow_html=True)
        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        custom_key = st.text_input("Custom API Key (optional)", type="password", placeholder="Using built-in demo key")
        api_key = custom_key.strip() or secret_key
    else:
        api_key = st.text_input("Sarvam API Key", type="password", placeholder="Paste your Sarvam key...")

    st.divider()
    lang_choice = st.selectbox("Language & Hosts", list(LANG_PRESETS.keys()))
    style = st.selectbox("Podcast Vibe", ["Chill Friends Explaining", "Fast Exam Crash Course", "Curiosity & Deep Dive"])
    pace = st.slider("Speaking Speed", 0.8, 1.3, 1.0, 0.05)

    st.divider()
    st.caption("Sarvam 105B • Bulbul v4 Pro • Saaras v4 • Mayura & Sarvam Translate")
    st.caption("All podcast voices are AI-generated.")

H1_VOICE, H2_VOICE, LANG_CODE, H1_NAME, H2_NAME, LANG_DESC = LANG_PRESETS[lang_choice]

# Workspace Top Bar (Home + Brand + PodBot + Corner Theme Toggle)
ws_back, ws_title, ws_sp, ws_bot, ws_theme = st.columns([1.2, 4.1, 2.3, 1.5, 1.6], vertical_alignment="center")
with ws_back:
    if st.button("← Home", key="back_home", use_container_width=True):
        st.session_state["view"] = "landing"
        st.rerun()
with ws_title:
    st.markdown(
        f"""
        <div class="brand-row">
            {BRAND_SVG}
            <span class="brand-name">PodNote Studio</span>
            <span class="brand-badge">{H1_NAME} & {H2_NAME}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
with ws_bot:
    render_podbot_popover(api_key, H1_VOICE, LANG_CODE)
with ws_theme:
    mode_lbl = "☀️ Paper Light" if IS_DARK else "🌙 Studio Dark"
    st.button(mode_lbl, key="nav_theme_studio", on_click=toggle_theme, use_container_width=True)

st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

# 4 Clean Workspace Tabs
ws_tab1, ws_tab2, ws_tab3, ws_tab4 = st.tabs([
    "🎙️ Podcast Studio",
    "💬 Ask the Hosts",
    "🧠 Revision & Translate",
    "📊 Beta Diagnostics",
])

# ------------------------------------------------------------------------------
# TAB 1: PODCAST STUDIO
# ------------------------------------------------------------------------------
with ws_tab1:
    left_col, right_col = st.columns([1, 1.15], gap="large")

    with left_col:
        with st.container(border=True):
            st.markdown("#### 1. Source Material")
            st.caption("Pick a quick sample or bring your own book chapter, PDF, or voice note:")
            sc1, sc2, sc3 = st.columns(3)
            if sc1.button("📖 Book", use_container_width=True):
                st.session_state["sample_text"] = SAMPLES["📖 Book Chapter"]
            if sc2.button("⚡ Tech", use_container_width=True):
                st.session_state["sample_text"] = SAMPLES["⚡ Engineering"]
            if sc3.button("📜 History", use_container_width=True):
                st.session_state["sample_text"] = SAMPLES["📜 History / UPSC"]

            in_t1, in_t2, in_t3 = st.tabs(["📝 Notes", "📄 PDF", "🎙️ Voice / Mic"])
            raw_notes = ""

            with in_t1:
                pasted = st.text_area(
                    "Study notes or book excerpt",
                    value=st.session_state.get("sample_text", ""),
                    height=205,
                    placeholder="Paste chapter notes or click a sample button above...",
                    label_visibility="collapsed",
                )
                if pasted.strip():
                    raw_notes = pasted.strip()

            with in_t2:
                use_doc_ai = st.toggle("✨ Try Sarvam Document AI (auto-fallback to PyPDF)", value=False)
                pdf = st.file_uploader("Upload book chapter or lecture PDF", type=["pdf"])
                if pdf:
                    extracted = ""
                    if use_doc_ai and api_key:
                        try:
                            client = SarvamAI(api_subscription_key=api_key, timeout=90)
                            if hasattr(client, "document_intelligence"):
                                with st.spinner("Parsing via Sarvam Document AI..."):
                                    doc_resp = client.document_intelligence.extract(file=(pdf.name, pdf.getvalue(), "application/pdf"))
                                    extracted = getattr(doc_resp, "text", "") or str(doc_resp)
                        except Exception:
                            st.caption("Document AI unavailable for this key/PDF — parsed cleanly with PyPDF.")
                    if not extracted.strip():
                        reader = PdfReader(pdf)
                        extracted = "\n".join(p.extract_text() or "" for p in reader.pages[:5]).strip()
                        st.success(f"Loaded {len(reader.pages)} page(s) from PDF.")
                    raw_notes = extracted

            with in_t3:
                st.caption("Record live with your mic or upload a voice memo (<30s) — transcribed via Sarvam Saaras v4.")
                mic_audio = st.audio_input("🎤 Dictate study notes live") if hasattr(st, "audio_input") else None
                audio_clip = st.file_uploader("Or upload WAV / MP3 / M4A", type=["wav", "mp3", "m4a", "ogg"])
                active_audio = mic_audio or audio_clip
                if active_audio and st.button("🗣️ Transcribe with Saaras v4", use_container_width=True):
                    if not api_key:
                        st.error("Add your Sarvam API Key in the left sidebar first.")
                    else:
                        client = SarvamAI(api_subscription_key=api_key, timeout=90)
                        with st.spinner("Transcribing audio with Saaras v4..."):
                            try:
                                fname = getattr(active_audio, "name", "mic_note.wav")
                                ftype = getattr(active_audio, "type", None) or "audio/wav"
                                stt_resp = client.speech_to_text.transcribe(
                                    file=(fname, active_audio.getvalue(), ftype),
                                    model="saaras:v4",
                                    mode="transcribe",
                                )
                                st.session_state["sample_text"] = stt_resp.transcript
                                st.success("Transcribed! Loaded into Notes.")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Saaras STT error: {e}")

            st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)
            if st.button("✨ Step 1: Generate Script & Revision", type="primary", use_container_width=True):
                if not api_key:
                    st.error("Add your Sarvam API Key in the left sidebar first.")
                elif not raw_notes:
                    st.warning("Click a sample button, paste notes, upload a PDF, or transcribe a voice note.")
                else:
                    client = SarvamAI(api_subscription_key=api_key, timeout=90)
                    with st.spinner("Writing 2-host script & revision takeaways..."):
                        try:
                            script_txt, rev_txt = generate_script_and_revision(client, raw_notes, LANG_DESC, style)
                            st.session_state["source_notes"] = raw_notes
                            st.session_state["script"] = script_txt
                            st.session_state["revision"] = rev_txt
                            st.session_state["qa_history"] = []
                            st.session_state.pop("translated_revision", None)
                            st.session_state.pop("turn_audios", None)
                            st.session_state.pop("metrics", None)
                            st.rerun()
                        except Exception as e:
                            st.error(f"Script error: {e}")

    with right_col:
        with st.container(border=True):
            st.markdown("#### 2. Studio Script & Audio Desk")
            if "script" in st.session_state:
                edited_script = st.text_area(
                    "Fine-tune lines or emotion tags before recording:",
                    value=st.session_state["script"],
                    height=195,
                )

                turns = []
                for line in edited_script.splitlines():
                    line = line.strip()
                    if line.upper().startswith("HOST1:"):
                        c = clean_line(line.split(":", 1)[1])
                        if c:
                            turns.append((H1_NAME, H1_VOICE, c, "bubble-1"))
                    elif line.upper().startswith("HOST2:"):
                        c = clean_line(line.split(":", 1)[1])
                        if c:
                            turns.append((H2_NAME, H2_VOICE, c, "bubble-2"))

                if st.button("🎧 Step 2: Record 24kHz Podcast", type="primary", use_container_width=True):
                    if not api_key:
                        st.error("Add your Sarvam API Key in the sidebar.")
                    elif not turns:
                        st.error("No valid HOST1:/HOST2: lines found.")
                    else:
                        client = SarvamAI(api_subscription_key=api_key, timeout=90)
                        progress = st.progress(0, text="Streaming 24kHz audio...")
                        audios, latencies, tags_used = [], [], []
                        total_chars = 0
                        try:
                            for i, (name, voice, text_line, _) in enumerate(turns):
                                audio_bytes, lat = record_single_turn(client, voice, text_line, LANG_CODE, pace)
                                audios.append(audio_bytes)
                                latencies.append(lat)
                                total_chars += len(text_line)
                                tags_used.extend(re.findall(r'<[^>]+>|\[[^\]]+\]', text_line))
                                progress.progress((i + 1) / len(turns), text=f"Recorded {name} ({i+1}/{len(turns)}) • {lat}s")
                            progress.empty()
                            st.session_state["turn_audios"] = audios
                            st.session_state["metrics"] = {
                                "total_time": round(sum(latencies), 2),
                                "avg_latency": round(sum(latencies) / len(latencies), 2),
                                "turns": len(turns),
                                "chars": total_chars,
                                "tags": sorted(set(tags_used)) or ["None"],
                            }
                        except Exception as e:
                            st.error(f"Audio error: {e}")

                if st.session_state.get("turn_audios"):
                    full_audio = b"".join(st.session_state["turn_audios"])
                    st.divider()
                    st.markdown(f"**🎵 Now Playing — {H1_NAME} & {H2_NAME}** *(24kHz AI-Generated Voice)*")
                    st.audio(full_audio, format="audio/mp3")
                    st.download_button(
                        "⬇️ Download Full Podcast MP3",
                        full_audio,
                        file_name="podnote_episode.mp3",
                        mime="audio/mp3",
                        use_container_width=True,
                    )

                    with st.expander("🎚️ Interactive Transcript & Per-Line Retake", expanded=False):
                        st.caption("Edit a line above or click Retake to re-record just that single turn.")
                        for i, (name, voice, text_line, css_class) in enumerate(turns):
                            if i < len(st.session_state["turn_audios"]):
                                c_txt, c_btn = st.columns([4.2, 1], vertical_alignment="center")
                                c_txt.markdown(
                                    f'<div class="{css_class}"><div class="host-tag">{name}</div>{text_line}</div>',
                                    unsafe_allow_html=True,
                                )
                                if c_btn.button("🔄 Retake", key=f"retake_{i}", use_container_width=True):
                                    if api_key:
                                        client = SarvamAI(api_subscription_key=api_key, timeout=90)
                                        with st.spinner(f"Retaking line {i+1}..."):
                                            new_bytes, _ = record_single_turn(client, voice, text_line, LANG_CODE, pace)
                                            st.session_state["turn_audios"][i] = new_bytes
                                            st.rerun()
            else:
                st.markdown(
                    """
                    <div class="empty-box">
                        <div style="font-size:2rem;">🎧</div>
                        <h4>Your Studio Desk Is Ready</h4>
                        <p>Select a sample topic, drop a PDF, or dictate a voice note on the left, then click <b>Generate Script & Revision</b>.</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

# ------------------------------------------------------------------------------
# TAB 2: ASK THE HOSTS (LIVE VOICE Q&A)
# ------------------------------------------------------------------------------
with ws_tab2:
    with st.container(border=True):
        st.markdown("#### 💬 Interrupt & Ask the Hosts")
        st.caption(f"Type or speak a follow-up question—{H1_NAME} & {H2_NAME} will answer aloud.")

        if not st.session_state.get("source_notes"):
            st.markdown(
                """
                <div class="empty-box">
                    <div style="font-size:1.9rem;">💬</div>
                    <h4>Generate an Episode First</h4>
                    <p>Head to the <b>Podcast Studio</b> tab and generate a script so the hosts know your source material.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            q_col1, q_col2 = st.columns([4, 1], vertical_alignment="center")
            user_q = q_col1.text_input(
                "Ask a question",
                placeholder="e.g., Give me a relatable real-life example of this concept...",
                label_visibility="collapsed",
            )
            if q_col2.button("🎙️ Ask Hosts", type="primary", use_container_width=True):
                if not api_key:
                    st.error("Add your Sarvam API Key in the sidebar.")
                elif not user_q.strip():
                    st.warning("Type a question first.")
                else:
                    client = SarvamAI(api_subscription_key=api_key, timeout=90)
                    with st.spinner(f"{H1_NAME} & {H2_NAME} are recording an answer..."):
                        try:
                            qa_script = generate_host_qa(
                                client,
                                st.session_state["source_notes"],
                                user_q.strip(),
                                LANG_DESC,
                            )
                            qa_turns, qa_audio = [], bytearray()
                            for line in qa_script.splitlines():
                                line = line.strip()
                                if line.upper().startswith("HOST1:"):
                                    c = clean_line(line.split(":", 1)[1])
                                    if c:
                                        b, _ = record_single_turn(client, H1_VOICE, c, LANG_CODE, pace)
                                        qa_audio.extend(b)
                                        qa_turns.append((H1_NAME, c, "bubble-1"))
                                elif line.upper().startswith("HOST2:"):
                                    c = clean_line(line.split(":", 1)[1])
                                    if c:
                                        b, _ = record_single_turn(client, H2_VOICE, c, LANG_CODE, pace)
                                        qa_audio.extend(b)
                                        qa_turns.append((H2_NAME, c, "bubble-2"))
                            st.session_state["qa_history"].insert(
                                0, {"question": user_q.strip(), "turns": qa_turns, "audio": bytes(qa_audio)}
                            )
                        except Exception as e:
                            st.error(f"Host Q&A error: {e}")

            if st.session_state["qa_history"]:
                st.divider()
                for item in st.session_state["qa_history"]:
                    st.markdown(f"**🙋 You asked:** {item['question']}")
                    st.audio(item["audio"], format="audio/mp3")
                    for name, txt, css in item["turns"]:
                        st.markdown(
                            f'<div class="{css}"><div class="host-tag">{name} • Live Reply</div>{txt}</div>',
                            unsafe_allow_html=True,
                        )
                    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

# ------------------------------------------------------------------------------
# TAB 3: QUICK REVISION & 10-LANGUAGE TRANSLATOR
# ------------------------------------------------------------------------------
with ws_tab3:
    if not st.session_state.get("revision"):
        with st.container(border=True):
            st.markdown(
                """
                <div class="empty-box">
                    <div style="font-size:1.9rem;">🧠</div>
                    <h4>No Revision Card Yet</h4>
                    <p>Generate a podcast in the <b>Podcast Studio</b> tab to unlock your key takeaways, quiz questions, and 10-language translator.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        rev_l, rev_r = st.columns(2, gap="large")
        with rev_l:
            with st.container(border=True):
                st.markdown("#### 🧠 Quick Revision Card (English)")
                st.markdown(st.session_state["revision"])

        with rev_r:
            with st.container(border=True):
                st.markdown("#### 🌐 10-Language Translator")
                tr_engine = st.selectbox(
                    "Translation Model & Style",
                    ["Mayura v1 (Casual Colloquial)", "Sarvam Translate (Formal Academic)"],
                )
                tr_c1, tr_c2 = st.columns([2.2, 1], vertical_alignment="center")
                target_lang_label = tr_c1.selectbox(
                    "Target language",
                    list(TRANSLATE_LANGS.keys()),
                    label_visibility="collapsed",
                )
                if tr_c2.button("Translate", type="primary", use_container_width=True):
                    if not api_key:
                        st.error("Add your Sarvam API Key in the sidebar.")
                    else:
                        client = SarvamAI(api_subscription_key=api_key, timeout=90)
                        use_sarvam_tr = "Sarvam Translate" in tr_engine
                        with st.spinner(f"Translating to {target_lang_label}..."):
                            try:
                                tr_resp = client.text.translate(
                                    input=st.session_state["revision"][:990],
                                    source_language_code="en-IN",
                                    target_language_code=TRANSLATE_LANGS[target_lang_label],
                                    model="sarvam-translate:v1" if use_sarvam_tr else "mayura:v1",
                                    mode="formal" if use_sarvam_tr else "modern-colloquial",
                                )
                                st.session_state["translated_revision"] = (
                                    target_lang_label,
                                    tr_engine,
                                    tr_resp.translated_text,
                                )
                            except Exception:
                                # Graceful fallback to Mayura v1
                                tr_resp = client.text.translate(
                                    input=st.session_state["revision"][:990],
                                    source_language_code="en-IN",
                                    target_language_code=TRANSLATE_LANGS[target_lang_label],
                                    model="mayura:v1",
                                    mode="modern-colloquial",
                                )
                                st.session_state["translated_revision"] = (
                                    target_lang_label,
                                    "Mayura v1",
                                    tr_resp.translated_text,
                                )

                if st.session_state.get("translated_revision"):
                    lang_lbl, eng_lbl, tr_text = st.session_state["translated_revision"]
                    st.divider()
                    st.markdown(f"**{lang_lbl}** *({eng_lbl})*")
                    st.markdown(tr_text)
                else:
                    st.caption("Pick any of the 10 Indian languages above and click Translate.")

# ------------------------------------------------------------------------------
# TAB 4: BETA TESTER DIAGNOSTICS
# ------------------------------------------------------------------------------
with ws_tab4:
    with st.container(border=True):
        st.markdown("#### 📊 Beta Tester Telemetry & Sarvam Stack")
        m = st.session_state.get("metrics")
        if m:
            d1, d2, d3, d4 = st.columns(4)
            d1.metric("Total Synthesis Time", f"{m['total_time']}s")
            d2.metric("Avg Latency / Turn", f"{m['avg_latency']}s")
            d3.metric("Turns Streamed", m["turns"])
            d4.metric("Total Characters", m["chars"])
            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
            st.write("**Emotion & Sound Tags Triggered:**", ", ".join(m["tags"]))
            st.write("**Audio Config:** `bulbul:v4-pro` • `24000 Hz` MP3 streaming • Auto-chunked under 420 chars")
        else:
            st.info("Record a podcast in the **Podcast Studio** tab to populate live latency and tag diagnostics.")

        st.divider()
        st.markdown(
            """
            <div class="card-grid-4">
                <div class="clean-card">
                    <div class="card-title">🧠 Sarvam 105B</div>
                    <div class="card-desc">Podcast scripts, revision quiz, live Q&A, and PodBot study companion.</div>
                </div>
                <div class="clean-card">
                    <div class="card-title">🎧 Bulbul v4 Pro</div>
                    <div class="card-desc">24kHz multi-speaker audio, emotion cues, retakes, and spoken PodBot replies.</div>
                </div>
                <div class="clean-card">
                    <div class="card-title">🎙️ Saaras v4</div>
                    <div class="card-desc">Uploaded voice notes + live browser microphone dictation to study text.</div>
                </div>
                <div class="clean-card">
                    <div class="card-title">🌐 Mayura & Sarvam Translate</div>
                    <div class="card-desc">Colloquial and academic translation across 10 Indian languages.</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
