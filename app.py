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

def toggle_theme():
    st.session_state["theme_mode"] = (
        "Light" if st.session_state["theme_mode"] == "Dark" else "Dark"
    )

# --- REFINED OBSIDIAN DARK & CRISP LIGHT PALETTES ---
THEMES = {
    "Dark": {
        "scheme": "dark",
        "bg": "#09090b",
        "bg_mesh": (
            "radial-gradient(ellipse 65% 45% at 15% 0%, rgba(99, 102, 241, 0.14), transparent),"
            "radial-gradient(ellipse 55% 40% at 85% 5%, rgba(236, 72, 153, 0.09), transparent)"
        ),
        "sidebar": "#0d0d12",
        "surface": "#121218",
        "surface_2": "#191922",
        "input": "#0d0d12",
        "text": "#f4f4f5",
        "text_body": "#d4d4d8",
        "muted": "#a1a1aa",
        "placeholder": "#71717a",
        "border": "#24242f",
        "border_hover": "#3f3f52",
        "accent": "#6366f1",
        "accent_hover": "#4f46e5",
        "accent_soft": "rgba(99, 102, 241, 0.14)",
        "accent_text": "#a5b4fc",
        "b1_bg": "rgba(99, 102, 241, 0.12)",
        "b1_border": "rgba(129, 140, 248, 0.28)",
        "b2_bg": "rgba(236, 72, 153, 0.11)",
        "b2_border": "rgba(244, 114, 182, 0.28)",
        "success_bg": "rgba(16, 185, 129, 0.12)",
        "success_border": "rgba(16, 185, 129, 0.30)",
        "success_text": "#6ee7b7",
        "shadow": "0 12px 32px rgba(0, 0, 0, 0.42)",
    },
    "Light": {
        "scheme": "light",
        "bg": "#f8fafc",
        "bg_mesh": (
            "radial-gradient(ellipse 65% 45% at 15% 0%, rgba(79, 70, 229, 0.07), transparent),"
            "radial-gradient(ellipse 55% 40% at 85% 5%, rgba(219, 39, 119, 0.05), transparent)"
        ),
        "sidebar": "#ffffff",
        "surface": "#ffffff",
        "surface_2": "#f1f5f9",
        "input": "#ffffff",
        "text": "#0f172a",
        "text_body": "#334155",
        "muted": "#64748b",
        "placeholder": "#94a3b8",
        "border": "#e2e8f0",
        "border_hover": "#cbd5e1",
        "accent": "#4f46e5",
        "accent_hover": "#4338ca",
        "accent_soft": "#eef2ff",
        "accent_text": "#4338ca",
        "b1_bg": "#eef2ff",
        "b1_border": "#c7d2fe",
        "b2_bg": "#fdf2f8",
        "b2_border": "#fbcfe8",
        "success_bg": "#ecfdf5",
        "success_border": "#a7f3d0",
        "success_text": "#047857",
        "shadow": "0 6px 24px rgba(15, 23, 42, 0.06)",
    },
}

T = THEMES[st.session_state["theme_mode"]]
IS_LANDING = st.session_state["view"] == "landing"

# --- GLOBAL THEME-BULLETPROOF CSS ---
sidebar_css = (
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

st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root, html, body, .stApp {{
    color-scheme: {T["scheme"]} !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
}}

.stDeployButton, footer, #MainMenu {{ visibility: hidden !important; }}

header[data-testid="stHeader"] {{
    background: transparent !important;
    height: 2.5rem !important;
}}
header[data-testid="stHeader"] button,
[data-testid="collapsedControl"] button {{
    color: {T["text"]} !important;
}}

.stApp, [data-testid="stAppViewContainer"] {{
    background-color: {T["bg"]} !important;
    background-image: {T["bg_mesh"]} !important;
    color: {T["text"]} !important;
}}

.block-container {{
    padding-top: 1.6rem !important;
    padding-bottom: 4rem !important;
    max-width: 1220px !important;
}}

{sidebar_css}

/* Sidebar */
section[data-testid="stSidebar"],
section[data-testid="stSidebar"] > div {{
    background-color: {T["sidebar"]} !important;
    border-right: 1px solid {T["border"]} !important;
}}
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] span {{
    color: {T["text"]} !important;
}}

/* General Typography */
.stApp h1, .stApp h2, .stApp h3, .stApp h4 {{
    color: {T["text"]} !important;
    letter-spacing: -0.025em !important;
}}
.stApp p, .stApp li {{
    color: {T["text_body"]} !important;
}}
[data-testid="stWidgetLabel"] p {{
    color: {T["text"]} !important;
    font-weight: 500 !important;
    font-size: 0.88rem !important;
}}
[data-testid="stCaptionContainer"] p, .stCaption {{
    color: {T["muted"]} !important;
}}

/* Native Bordered Containers -> Rounded SaaS Cards */
[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: {T["surface"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 18px !important;
    padding: 18px 20px !important;
    box-shadow: {T["shadow"]} !important;
}}

/* Text Inputs & Textareas */
.stTextArea textarea,
.stTextInput input {{
    background-color: {T["input"]} !important;
    color: {T["text"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 12px !important;
    caret-color: {T["accent"]} !important;
}}
.stTextArea textarea::placeholder,
.stTextInput input::placeholder {{
    color: {T["placeholder"]} !important;
    opacity: 1 !important;
}}
.stTextArea textarea:focus,
.stTextInput input:focus {{
    border-color: {T["accent"]} !important;
    box-shadow: 0 0 0 3px {T["accent_soft"]} !important;
}}
/* Password eye icon */
.stTextInput button {{
    color: {T["muted"]} !important;
    background: transparent !important;
    border: none !important;
}}

/* Selectbox & Popover Menus (Fixes Dark/Light Mismatch) */
div[data-baseweb="select"] > div {{
    background-color: {T["input"]} !important;
    color: {T["text"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 12px !important;
}}
div[data-baseweb="select"] span,
div[data-baseweb="select"] div,
div[data-baseweb="select"] svg {{
    color: {T["text"]} !important;
    fill: {T["text"]} !important;
}}
div[data-baseweb="popover"],
div[data-baseweb="popover"] > div,
ul[data-baseweb="menu"] {{
    background-color: {T["surface"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 12px !important;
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

/* File Uploader */
[data-testid="stFileUploaderDropzone"] {{
    background-color: {T["surface_2"]} !important;
    border: 1.5px dashed {T["border_hover"]} !important;
    border-radius: 14px !important;
    color: {T["text"]} !important;
}}
[data-testid="stFileUploaderDropzone"] small,
[data-testid="stFileUploaderDropzone"] span,
[data-testid="stFileUploaderDropzone"] div {{
    color: {T["text_body"]} !important;
}}
[data-testid="stFileUploaderDropzone"] button {{
    background-color: {T["surface"]} !important;
    color: {T["text"]} !important;
    border: 1px solid {T["border_hover"]} !important;
    border-radius: 10px !important;
}}

/* Buttons */
div.stButton > button[kind="primary"] {{
    background-color: {T["accent"]} !important;
    background-image: linear-gradient(135deg, {T["accent"]}, #7c3aed) !important;
    color: #ffffff !important;
    border: 1px solid transparent !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
    padding: 0.52rem 1rem !important;
    transition: all 0.18s ease !important;
    box-shadow: 0 4px 14px rgba(99, 102, 241, 0.25) !important;
}}
div.stButton > button[kind="primary"] p,
div.stButton > button[kind="primary"] span {{
    color: #ffffff !important;
}}
div.stButton > button[kind="primary"]:hover {{
    filter: brightness(1.08);
    transform: translateY(-1px);
}}

div.stButton > button[kind="secondary"],
div.stDownloadButton > button {{
    background-color: {T["surface"]} !important;
    color: {T["text"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 12px !important;
    font-weight: 500 !important;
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
    border-color: {T["border_hover"]} !important;
}}

/* Clean Rounded Pill Tabs */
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
    font-size: 0.88rem !important;
}}
.stTabs [aria-selected="true"] {{
    background-color: {T["surface"]} !important;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08) !important;
}}
.stTabs [aria-selected="true"] p {{
    color: {T["text"]} !important;
}}
.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {{
    display: none !important;
}}

/* Expanders & Metrics */
[data-testid="stExpander"] {{
    background-color: {T["surface"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 14px !important;
}}
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p,
[data-testid="stExpander"] summary svg {{
    color: {T["text"]} !important;
    fill: {T["text"]} !important;
}}
[data-testid="stMetric"] {{
    background-color: {T["surface_2"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 14px !important;
    padding: 14px 16px !important;
}}
[data-testid="stMetricLabel"] p {{ color: {T["muted"]} !important; }}
[data-testid="stMetricValue"] div {{ color: {T["text"]} !important; }}

/* Divider */
hr {{ border-color: {T["border"]} !important; }}

/* --- CUSTOM UI 1 (LANDING) & UI 2 (STUDIO) COMPONENTS --- */
.brand-row {{
    display: flex;
    align-items: center;
    gap: 10px;
    padding-top: 4px;
}}
.brand-icon {{
    width: 34px;
    height: 34px;
    border-radius: 10px;
    background: linear-gradient(135deg, {T["accent"]}, #7c3aed);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 1.05rem;
    color: #fff;
    box-shadow: 0 4px 12px rgba(99, 102, 241, 0.28);
}}
.brand-name {{
    font-size: 1.08rem;
    font-weight: 800;
    color: {T["text"]};
    letter-spacing: -0.02em;
}}
.brand-badge {{
    font-size: 0.72rem;
    font-weight: 600;
    padding: 3px 9px;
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
    font-weight: 600;
    color: {T["accent_text"]};
    background: {T["accent_soft"]};
    border: 1px solid {T["border"]};
    padding: 5px 13px;
    border-radius: 999px;
    margin-bottom: 18px;
}}
.pulse-dot {{
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #22c55e;
    box-shadow: 0 0 8px #22c55e;
    display: inline-block;
}}
.landing-h1 {{
    font-size: 3.15rem;
    font-weight: 800;
    line-height: 1.08;
    letter-spacing: -0.035em;
    color: {T["text"]};
    margin: 0 0 16px 0;
}}
.landing-h1 span {{
    background: linear-gradient(90deg, {T["accent"]}, #ec4899);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}}
.landing-sub {{
    font-size: 1.05rem;
    line-height: 1.6;
    color: {T["muted"]};
    margin-bottom: 24px;
    max-width: 540px;
}}

/* Landing Right Preview Mockup */
.preview-shell {{
    background: {T["surface"]};
    border: 1px solid {T["border"]};
    border-radius: 22px;
    padding: 22px 24px;
    box-shadow: {T["shadow"]};
}}
.preview-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 14px;
    margin-bottom: 14px;
    border-bottom: 1px solid {T["border"]};
    font-size: 0.8rem;
    font-weight: 600;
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

/* Language Strip */
.lang-strip {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    background: {T["surface"]};
    border: 1px solid {T["border"]};
    border-radius: 16px;
    padding: 13px 20px;
    margin: 28px 0 36px 0;
}}
.lang-strip-lbl {{
    font-size: 0.82rem;
    font-weight: 600;
    color: {T["muted"]};
}}
.lang-scripts {{
    display: flex;
    flex-wrap: wrap;
    gap: 14px;
    font-size: 0.86rem;
    font-weight: 500;
    color: {T["text"]};
}}

/* Feature & Stack Cards */
.sec-kicker {{
    font-size: 0.76rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: {T["accent_text"]};
    margin-bottom: 6px;
}}
.sec-title {{
    font-size: 1.65rem;
    font-weight: 800;
    color: {T["text"]};
    letter-spacing: -0.025em;
    margin: 0 0 18px 0;
}}
.card-grid-3 {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
    gap: 16px;
    margin-bottom: 36px;
}}
.card-grid-4 {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 14px;
    margin-bottom: 24px;
}}
.clean-card {{
    background: {T["surface"]};
    border: 1px solid {T["border"]};
    border-radius: 18px;
    padding: 20px 22px;
    box-shadow: {T["shadow"]};
}}
.card-icon {{
    width: 38px;
    height: 38px;
    border-radius: 11px;
    background: {T["accent_soft"]};
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 1.1rem;
    margin-bottom: 12px;
}}
.card-title {{
    font-size: 1rem;
    font-weight: 700;
    color: {T["text"]};
    margin-bottom: 6px;
}}
.card-desc {{
    font-size: 0.86rem;
    line-height: 1.55;
    color: {T["muted"]};
}}

/* Speaker Bubbles & Status Chips */
.bubble-1 {{
    background: {T["b1_bg"]};
    border: 1px solid {T["b1_border"]};
    border-left: 3px solid {T["accent"]};
    padding: 10px 14px;
    border-radius: 6px 14px 14px 6px;
    margin-bottom: 9px;
    color: {T["text"]};
    font-size: 0.9rem;
    line-height: 1.45;
}}
.bubble-2 {{
    background: {T["b2_bg"]};
    border: 1px solid {T["b2_border"]};
    border-left: 3px solid #ec4899;
    padding: 10px 14px;
    border-radius: 6px 14px 14px 6px;
    margin-bottom: 9px;
    color: {T["text"]};
    font-size: 0.9rem;
    line-height: 1.45;
}}
.host-tag {{
    font-size: 0.7rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.07em;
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
    font-weight: 600;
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
</style>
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


# ==============================================================================
# UI 1: ELEGANT SAAS LANDING PAGE
# ==============================================================================
if IS_LANDING:
    # Top Navbar with Corner Theme Toggle
    nav_l, nav_sp, nav_theme, nav_cta = st.columns([3.5, 4.5, 1.3, 1.7], vertical_alignment="center")
    with nav_l:
        st.markdown(
            """
            <div class="brand-row">
                <span class="brand-icon">🎙️</span>
                <span class="brand-name">PodNote Studio</span>
                <span class="brand-badge">Sarvam AI</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with nav_theme:
        mode_lbl = "☀️ Light" if st.session_state["theme_mode"] == "Dark" else "🌙 Dark"
        st.button(mode_lbl, key="nav_theme_landing", on_click=toggle_theme, use_container_width=True)
    with nav_cta:
        if st.button("Open Studio →", key="nav_launch", type="primary", use_container_width=True):
            st.session_state["view"] = "studio"
            st.rerun()

    st.markdown("<div style='height: 26px;'></div>", unsafe_allow_html=True)

    # Hero Split Layout
    hero_l, hero_r = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    with hero_l:
        st.markdown(
            """
            <div class="hero-kicker"><span class="pulse-dot"></span> NotebookLM for India • 4 Sarvam AI Models</div>
            <div class="landing-h1">Listen, understand, and remember in <span>your own language.</span></div>
            <div class="landing-sub">Turn dense book chapters, lecture PDFs, and voice memos into expressive 2-host podcasts, interactive voice Q&A, and 1-click revision cards across English and 10 Indian languages.</div>
            """,
            unsafe_allow_html=True,
        )
        cta1, cta2, _ = st.columns([1.15, 1.25, 1])
        if cta1.button("🚀 Launch Studio →", key="hero_launch", type="primary", use_container_width=True):
            st.session_state["view"] = "studio"
            st.rerun()
        if cta2.button("📖 Try Book Sample", key="hero_sample", use_container_width=True):
            st.session_state["sample_text"] = SAMPLES["📖 Book Chapter"]
            st.session_state["view"] = "studio"
            st.rerun()

    with hero_r:
        st.markdown(
            """
            <div class="preview-shell">
                <div class="preview-top">
                    <span>🎧 LIVE STUDIO PREVIEW • HINGLISH</span>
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
                    <div class="host-tag">Shubh • Live Q&A</div>
                    Ohhh, so every small habit is literally a vote for the person you want to become!
                </div>
                <div style="display:flex; justify-content:space-between; align-items:center; margin-top:14px; padding-top:12px; border-top:1px solid var(--border, #24242f); font-size:0.78rem; opacity:0.75;">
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

    # 3-Column Workflow Section
    st.markdown(
        """
        <div class="sec-kicker">Workflow</div>
        <div class="sec-title">One calm studio for reading, listening, and retention</div>
        <div class="card-grid-3">
            <div class="clean-card">
                <div class="card-icon">📄</div>
                <div class="card-title">1. Drop any book, PDF, or voice note</div>
                <div class="card-desc">Paste chapter notes, upload lecture PDFs, or transcribe spoken voice memos directly with Sarvam Saaras STT.</div>
            </div>
            <div class="clean-card">
                <div class="card-icon">🎧</div>
                <div class="card-title">2. Record expressive 2-host banter</div>
                <div class="card-desc">Generate natural English, Hinglish, or Hindi episodes with emotion cues, sound reactions, and per-line studio retakes.</div>
            </div>
            <div class="clean-card">
                <div class="card-icon">💬</div>
                <div class="card-title">3. Interrupt, ask & revise in 10 languages</div>
                <div class="card-desc">Ask the hosts follow-up questions aloud and translate your Quick Revision Card into 10 Indian languages in one click.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Under the Hood: 4 Sarvam Models
    st.markdown(
        """
        <div class="sec-kicker">Under the hood</div>
        <div class="sec-title">Four Sarvam AI models working together</div>
        <div class="card-grid-4">
            <div class="clean-card">
                <div class="card-title">🧠 Sarvam 105B</div>
                <div class="card-desc">Writes natural 2-host banter scripts, Quick Revision Cards, and live Ask-the-Hosts answers.</div>
            </div>
            <div class="clean-card">
                <div class="card-title">🎧 Bulbul v4 Pro</div>
                <div class="card-desc">Streams 24kHz multi-speaker Indian voices with emotion tags and single-line retakes.</div>
            </div>
            <div class="clean-card">
                <div class="card-title">🎙️ Saaras v4</div>
                <div class="card-desc">Transcribes uploaded voice memos and short lecture clips directly into source notes.</div>
            </div>
            <div class="clean-card">
                <div class="card-title">🌐 Mayura v1</div>
                <div class="card-desc">Translates study takeaways into 10 Indian languages using modern-colloquial phrasing.</div>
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
    try:
        secret_key = st.secrets.get("SARVAM_API_KEY", "")
    except Exception:
        secret_key = ""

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
    st.caption("Sarvam 105B • Bulbul v4 Pro • Saaras v4 • Mayura v1")
    st.caption("All podcast voices are AI-generated.")

H1_VOICE, H2_VOICE, LANG_CODE, H1_NAME, H2_NAME, LANG_DESC = LANG_PRESETS[lang_choice]

# Workspace Top Bar (with Back to Home & Corner Theme Toggle)
ws_back, ws_title, ws_sp, ws_theme = st.columns([1.3, 4.5, 3.9, 1.3], vertical_alignment="center")
with ws_back:
    if st.button("← Home", key="back_home", use_container_width=True):
        st.session_state["view"] = "landing"
        st.rerun()
with ws_title:
    st.markdown(
        f"""
        <div class="brand-row">
            <span class="brand-icon">🎙️</span>
            <span class="brand-name">PodNote Studio</span>
            <span class="brand-badge">{H1_NAME} & {H2_NAME}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
with ws_theme:
    mode_lbl = "☀️ Light" if st.session_state["theme_mode"] == "Dark" else "🌙 Dark"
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

            in_t1, in_t2, in_t3 = st.tabs(["📝 Notes", "📄 PDF", "🎙️ Voice"])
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
                pdf = st.file_uploader("Upload book chapter or lecture PDF", type=["pdf"])
                if pdf:
                    reader = PdfReader(pdf)
                    raw_notes = "\n".join(p.extract_text() or "" for p in reader.pages[:5]).strip()
                    st.success(f"Loaded {len(reader.pages)} page(s) from PDF.")

            with in_t3:
                st.caption("Upload a voice memo or short lecture clip (<30s) for Saaras STT.")
                audio_clip = st.file_uploader("Upload WAV / MP3 / M4A", type=["wav", "mp3", "m4a", "ogg"])
                if audio_clip and st.button("🗣️ Transcribe with Saaras", use_container_width=True):
                    if not api_key:
                        st.error("Add your Sarvam API Key in the left sidebar first.")
                    else:
                        client = SarvamAI(api_subscription_key=api_key, timeout=90)
                        with st.spinner("Transcribing audio with Saaras v4..."):
                            try:
                                stt_resp = client.speech_to_text.transcribe(
                                    file=(audio_clip.name, audio_clip.getvalue(), audio_clip.type or "audio/wav"),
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
                            st.session_state["recorded_turns"] = turns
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
                        <div style="font-size:2rem;">🎙️</div>
                        <h4>Your Studio Desk Is Ready</h4>
                        <p>Select a sample topic, drop a PDF, or transcribe a voice note on the left, then click <b>Generate Script & Revision</b>.</p>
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
        st.caption(f"Ask a follow-up question about your current book or notes—{H1_NAME} & {H2_NAME} will answer aloud.")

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
# TAB 3: QUICK REVISION & 10-LANGUAGE MAYURA TRANSLATE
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
                st.markdown("#### 🌐 Mayura 10-Language Translator")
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
                        with st.spinner(f"Translating to {target_lang_label}..."):
                            try:
                                tr_resp = client.text.translate(
                                    input=st.session_state["revision"][:990],
                                    source_language_code="en-IN",
                                    target_language_code=TRANSLATE_LANGS[target_lang_label],
                                    model="mayura:v1",
                                    mode="modern-colloquial",
                                )
                                st.session_state["translated_revision"] = (
                                    target_lang_label,
                                    tr_resp.translated_text,
                                )
                            except Exception as e:
                                st.error(f"Mayura Translate error: {e}")

                if st.session_state.get("translated_revision"):
                    lang_lbl, tr_text = st.session_state["translated_revision"]
                    st.divider()
                    st.markdown(f"**{lang_lbl}** *(Mayura `modern-colloquial`)*")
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
                    <div class="card-desc">Script generation, revision quiz, and live Q&A responses.</div>
                </div>
                <div class="clean-card">
                    <div class="card-title">🎧 Bulbul v4 Pro</div>
                    <div class="card-desc">24kHz multi-speaker audio with emotion cues and retakes.</div>
                </div>
                <div class="clean-card">
                    <div class="card-title">🎙️ Saaras v4</div>
                    <div class="card-desc">Voice memo & lecture audio transcription to study notes.</div>
                </div>
                <div class="clean-card">
                    <div class="card-title">🌐 Mayura v1</div>
                    <div class="card-desc">Modern-colloquial translation across 10 Indian languages.</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
