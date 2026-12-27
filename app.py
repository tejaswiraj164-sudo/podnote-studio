import re
import time
import streamlit as st
from pypdf import PdfReader
from sarvamai import SarvamAI

st.set_page_config(page_title="PodNote Studio", page_icon="🎙️", layout="wide")

# --- THEME STATE (DARK / LIGHT MODE) ---
if "theme_mode" not in st.session_state:
    st.session_state["theme_mode"] = "Dark"

THEMES = {
    "Dark": {
        "bg": "#080b12",
        "bg_glow": (
            "radial-gradient(circle at 12% 8%, rgba(99, 102, 241, 0.16), transparent 38%),"
            "radial-gradient(circle at 88% 12%, rgba(236, 72, 153, 0.12), transparent 36%),"
            "radial-gradient(circle at 50% 95%, rgba(16, 185, 129, 0.08), transparent 40%)"
        ),
        "sidebar_bg": "#0d111c",
        "surface": "#111625",
        "surface_alt": "#161d31",
        "input_bg": "#0b0f1a",
        "hero_bg": "linear-gradient(135deg, #13192b 0%, #0e1322 100%)",
        "text": "#e2e8f0",
        "heading": "#f8fafc",
        "muted": "#94a3b8",
        "border": "rgba(148, 163, 184, 0.16)",
        "border_strong": "rgba(148, 163, 184, 0.28)",
        "pill_bg": "rgba(99, 102, 241, 0.12)",
        "pill_text": "#c7d2fe",
        "pill_border": "rgba(129, 140, 248, 0.28)",
        "title_grad": "linear-gradient(90deg, #a5b4fc, #f472b6, #fdba74)",
        "rev_bg": "linear-gradient(135deg, rgba(16, 185, 129, 0.10), rgba(6, 78, 59, 0.18))",
        "rev_border": "rgba(16, 185, 129, 0.32)",
        "qa_bg": "linear-gradient(135deg, rgba(251, 146, 60, 0.10), rgba(236, 72, 153, 0.10))",
        "qa_border": "rgba(251, 146, 60, 0.32)",
        "deck_bg": "linear-gradient(135deg, rgba(99, 102, 241, 0.16), rgba(236, 72, 153, 0.12))",
        "deck_border": "rgba(129, 140, 248, 0.34)",
        "b1_bg": "rgba(99, 102, 241, 0.14)",
        "b1_border": "rgba(99, 102, 241, 0.28)",
        "b2_bg": "rgba(236, 72, 153, 0.14)",
        "b2_border": "rgba(236, 72, 153, 0.28)",
        "shadow": "0 14px 38px rgba(0, 0, 0, 0.45)",
    },
    "Light": {
        "bg": "#f6f8fc",
        "bg_glow": (
            "radial-gradient(circle at 12% 8%, rgba(99, 102, 241, 0.10), transparent 40%),"
            "radial-gradient(circle at 88% 12%, rgba(236, 72, 153, 0.08), transparent 38%),"
            "radial-gradient(circle at 50% 95%, rgba(16, 185, 129, 0.06), transparent 40%)"
        ),
        "sidebar_bg": "#ffffff",
        "surface": "#ffffff",
        "surface_alt": "#f1f5f9",
        "input_bg": "#ffffff",
        "hero_bg": "linear-gradient(135deg, #ffffff 0%, #f1f5ff 100%)",
        "text": "#1e293b",
        "heading": "#0f172a",
        "muted": "#475569",
        "border": "rgba(15, 23, 42, 0.10)",
        "border_strong": "rgba(15, 23, 42, 0.20)",
        "pill_bg": "rgba(79, 70, 229, 0.08)",
        "pill_text": "#3730a3",
        "pill_border": "rgba(79, 70, 229, 0.22)",
        "title_grad": "linear-gradient(90deg, #4338ca, #db2777, #ea580c)",
        "rev_bg": "linear-gradient(135deg, #ecfdf5, #f0fdf4)",
        "rev_border": "rgba(16, 185, 129, 0.40)",
        "qa_bg": "linear-gradient(135deg, #fff7ed, #fdf2f8)",
        "qa_border": "rgba(249, 115, 22, 0.35)",
        "deck_bg": "linear-gradient(135deg, #eef2ff, #fdf2f8)",
        "deck_border": "rgba(99, 102, 241, 0.35)",
        "b1_bg": "#eef2ff",
        "b1_border": "rgba(99, 102, 241, 0.30)",
        "b2_bg": "#fdf2f8",
        "b2_border": "rgba(236, 72, 153, 0.30)",
        "shadow": "0 10px 30px rgba(15, 23, 42, 0.07)",
    },
}

# --- VOICE PAIRS & 10 INDIAN LANGUAGES ---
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

# --- SIDEBAR CONTROLS ---
with st.sidebar:
    st.markdown("### 🎙️ Studio Controls")

    # Theme Toggle
    t_col1, t_col2 = st.columns(2)
    if t_col1.button(
        "🌙 Dark",
        type="primary" if st.session_state["theme_mode"] == "Dark" else "secondary",
        use_container_width=True,
    ):
        st.session_state["theme_mode"] = "Dark"
        st.rerun()
    if t_col2.button(
        "☀️ Light",
        type="primary" if st.session_state["theme_mode"] == "Light" else "secondary",
        use_container_width=True,
    ):
        st.session_state["theme_mode"] = "Light"
        st.rerun()

    st.divider()

    try:
        secret_key = st.secrets.get("SARVAM_API_KEY", "")
    except Exception:
        secret_key = ""

    if secret_key:
        st.success("🔑 Studio API connected")
        custom_key = st.text_input("Use your own key (optional)", type="password", placeholder="Leave blank for demo key")
        api_key = custom_key.strip() or secret_key
    else:
        api_key = st.text_input("Sarvam API Key", type="password", placeholder="Paste your key...")

    lang_choice = st.selectbox("Language & Hosts", list(LANG_PRESETS.keys()))
    style = st.selectbox("Podcast Vibe", ["Chill Friends Explaining", "Fast Exam Crash Course", "Curiosity & Deep Dive"])
    pace = st.slider("Speaking Speed", 0.8, 1.3, 1.0, 0.05)

    st.divider()
    st.caption("Stack: Sarvam 105B • Bulbul v4 Pro • Saaras v4 • Mayura v1")
    st.caption("All podcast voices are AI-generated.")

# --- INJECT THEME-AWARE SAAS CSS ---
T = THEMES[st.session_state["theme_mode"]]

st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    :root {{
        --bg: {T["bg"]};
        --sidebar-bg: {T["sidebar_bg"]};
        --surface: {T["surface"]};
        --surface-alt: {T["surface_alt"]};
        --input-bg: {T["input_bg"]};
        --text: {T["text"]};
        --heading: {T["heading"]};
        --muted: {T["muted"]};
        --border: {T["border"]};
        --border-strong: {T["border_strong"]};
    }}

    html, body, [class*="css"] {{
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }}

    .stDeployButton, footer {{ visibility: hidden; }}

    header[data-testid="stHeader"] {{
        background: transparent !important;
    }}

    .stApp {{
        background-color: var(--bg) !important;
        background-image: {T["bg_glow"]} !important;
        color: var(--text) !important;
    }}

    .block-container {{
        padding-top: 2.2rem !important;
        padding-bottom: 3rem !important;
        max-width: 1280px !important;
    }}

    /* Sidebar */
    section[data-testid="stSidebar"] {{
        background-color: var(--sidebar-bg) !important;
        border-right: 1px solid var(--border) !important;
    }}
    section[data-testid="stSidebar"] * {{
        color: var(--text);
    }}

    /* Typography */
    .stApp h1, .stApp h2, .stApp h3, .stApp h4 {{
        color: var(--heading) !important;
        letter-spacing: -0.02em;
    }}
    .stApp p, .stApp li, [data-testid="stWidgetLabel"] p {{
        color: var(--text) !important;
    }}
    [data-testid="stCaptionContainer"] p, .stCaption {{
        color: var(--muted) !important;
    }}

    /* Inputs & Dropdowns */
    .stTextArea textarea, .stTextInput input {{
        background-color: var(--input-bg) !important;
        color: var(--text) !important;
        border: 1px solid var(--border-strong) !important;
        border-radius: 12px !important;
    }}
    .stTextArea textarea:focus, .stTextInput input:focus {{
        border-color: #6366f1 !important;
        box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.22) !important;
    }}
    div[data-baseweb="select"] > div {{
        background-color: var(--input-bg) !important;
        color: var(--text) !important;
        border: 1px solid var(--border-strong) !important;
        border-radius: 10px !important;
    }}
    div[data-baseweb="select"] span, div[data-baseweb="select"] svg {{
        color: var(--text) !important;
        fill: var(--text) !important;
    }}
    ul[data-baseweb="menu"] {{
        background-color: var(--surface) !important;
        border: 1px solid var(--border-strong) !important;
    }}
    ul[data-baseweb="menu"] li {{
        color: var(--text) !important;
    }}

    /* File Uploader */
    [data-testid="stFileUploaderDropzone"] {{
        background-color: var(--surface) !important;
        border: 1.5px dashed var(--border-strong) !important;
        border-radius: 14px !important;
    }}
    [data-testid="stFileUploaderDropzone"] * {{
        color: var(--text) !important;
    }}

    /* Segmented Tabs */
    .stTabs [data-baseweb="tab-list"] {{
        background-color: var(--surface-alt);
        padding: 4px;
        border-radius: 12px;
        border: 1px solid var(--border);
        gap: 4px;
    }}
    .stTabs [data-baseweb="tab"] {{
        border-radius: 9px !important;
        padding: 6px 14px !important;
        color: var(--muted) !important;
        font-weight: 600 !important;
    }}
    .stTabs [aria-selected="true"] {{
        background-color: var(--surface) !important;
        color: var(--heading) !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
    }}
    .stTabs [data-baseweb="tab-highlight"] {{
        display: none;
    }}

    /* Buttons */
    div.stButton > button[kind="primary"] {{
        background: linear-gradient(135deg, #4f46e5, #7c3aed, #db2777) !important;
        border: none !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        color: #ffffff !important;
        transition: all 0.2s ease !important;
        box-shadow: 0 4px 14px rgba(99, 102, 241, 0.30) !important;
    }}
    div.stButton > button[kind="primary"] p {{
        color: #ffffff !important;
    }}
    div.stButton > button[kind="primary"]:hover {{
        transform: translateY(-1px);
        box-shadow: 0 8px 22px rgba(219, 39, 119, 0.36) !important;
    }}
    div.stButton > button[kind="secondary"], div.stDownloadButton > button {{
        background-color: var(--surface) !important;
        color: var(--text) !important;
        border: 1px solid var(--border-strong) !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        transition: all 0.15s ease !important;
    }}
    div.stButton > button[kind="secondary"]:hover, div.stDownloadButton > button:hover {{
        border-color: #6366f1 !important;
        background-color: var(--surface-alt) !important;
    }}

    /* Expanders & Metrics */
    [data-testid="stExpander"] {{
        background-color: var(--surface) !important;
        border: 1px solid var(--border) !important;
        border-radius: 14px !important;
    }}
    [data-testid="stExpander"] summary p {{
        color: var(--heading) !important;
        font-weight: 600 !important;
    }}
    [data-testid="stMetric"] {{
        background-color: var(--surface-alt);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 10px 14px;
    }}
    [data-testid="stMetricValue"] {{
        color: var(--heading) !important;
    }}

    /* Hero Card */
    .hero-box {{
        position: relative;
        overflow: hidden;
        background: {T["hero_bg"]};
        border: 1px solid var(--border-strong);
        border-radius: 22px;
        padding: 26px 32px;
        margin-bottom: 14px;
        box-shadow: {T["shadow"]};
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 20px;
    }}
    .hero-box::before {{
        content: "";
        position: absolute;
        top: 0; left: 0; right: 0; height: 3px;
        background: linear-gradient(90deg, #6366f1, #ec4899, #f97316, #6366f1);
    }}
    .on-air {{
        display: inline-flex;
        align-items: center;
        gap: 7px;
        background: rgba(239, 68, 68, 0.12);
        border: 1px solid rgba(239, 68, 68, 0.35);
        color: #ef4444;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        padding: 4px 11px;
        border-radius: 999px;
        margin-bottom: 10px;
    }}
    .pulse-dot {{
        width: 7px; height: 7px;
        background: #ef4444;
        border-radius: 50%;
        box-shadow: 0 0 8px #ef4444;
        animation: pulse 1.6s infinite;
    }}
    @keyframes pulse {{
        0%, 100% {{ opacity: 1; transform: scale(1); }}
        50% {{ opacity: 0.35; transform: scale(1.3); }}
    }}
    .hero-title {{
        font-size: 2.35rem;
        font-weight: 800;
        letter-spacing: -0.03em;
        background: {T["title_grad"]};
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
        line-height: 1.15;
    }}
    .hero-sub {{
        color: var(--muted);
        font-size: 0.96rem;
        margin-top: 8px;
        max-width: 720px;
        line-height: 1.5;
    }}
    .pill-row {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; }}
    .pill {{
        background: {T["pill_bg"]};
        border: 1px solid {T["pill_border"]};
        color: {T["pill_text"]};
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 600;
    }}

    /* Language Banner */
    .lang-strip {{
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 10px 18px;
        margin-bottom: 24px;
        font-size: 0.82rem;
    }}
    .lang-strip-label {{
        color: var(--muted);
        font-weight: 600;
    }}
    .lang-scripts {{
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
        color: var(--heading);
        font-weight: 500;
    }}

    /* Equalizer */
    .eq-wrap {{
        display: flex;
        align-items: flex-end;
        gap: 5px;
        height: 54px;
        padding: 12px 16px;
        background: var(--surface-alt);
        border: 1px solid var(--border);
        border-radius: 16px;
        flex-shrink: 0;
    }}
    .eq-bar {{
        width: 5px;
        border-radius: 4px;
        background: linear-gradient(180deg, #ec4899, #6366f1);
        animation: bounce 1.1s ease-in-out infinite;
    }}
    .eq-bar:nth-child(1) {{ height: 18px; animation-delay: 0.0s; }}
    .eq-bar:nth-child(2) {{ height: 42px; animation-delay: 0.15s; }}
    .eq-bar:nth-child(3) {{ height: 28px; animation-delay: 0.3s; }}
    .eq-bar:nth-child(4) {{ height: 48px; animation-delay: 0.45s; }}
    .eq-bar:nth-child(5) {{ height: 24px; animation-delay: 0.6s; }}
    .eq-bar:nth-child(6) {{ height: 38px; animation-delay: 0.2s; }}
    @keyframes bounce {{
        0%, 100% {{ transform: scaleY(0.45); opacity: 0.7; }}
        50% {{ transform: scaleY(1); opacity: 1; }}
    }}

    /* Cards & Bubbles */
    .empty-studio {{
        border: 1.5px dashed var(--border-strong);
        background: var(--surface);
        border-radius: 18px;
        padding: 48px 28px;
        text-align: center;
        color: var(--muted);
        margin-top: 12px;
    }}
    .empty-studio h4 {{ color: var(--heading); margin: 14px 0 6px 0; font-size: 1.15rem; }}

    .audio-deck {{
        background: {T["deck_bg"]};
        border: 1px solid {T["deck_border"]};
        border-radius: 16px;
        padding: 14px 18px;
        margin: 14px 0 10px 0;
    }}
    .deck-header {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 0.86rem;
        font-weight: 700;
        color: var(--heading);
    }}

    .revision-card {{
        background: {T["rev_bg"]};
        border: 1px solid {T["rev_border"]};
        border-radius: 16px;
        padding: 18px 22px;
        margin-top: 16px;
        color: var(--text);
    }}
    .revision-card h4 {{ margin-top: 0; color: var(--heading) !important; }}

    .qa-card {{
        background: {T["qa_bg"]};
        border: 1px solid {T["qa_border"]};
        border-radius: 16px;
        padding: 14px 18px;
        margin: 16px 0 10px 0;
        color: var(--heading);
    }}

    .bubble-1 {{
        background: {T["b1_bg"]};
        border: 1px solid {T["b1_border"]};
        border-left: 4px solid #6366f1;
        padding: 10px 14px;
        border-radius: 0 12px 12px 0;
        margin-bottom: 8px;
        color: var(--text);
    }}
    .bubble-2 {{
        background: {T["b2_bg"]};
        border: 1px solid {T["b2_border"]};
        border-left: 4px solid #ec4899;
        padding: 10px 14px;
        border-radius: 0 12px 12px 0;
        margin-bottom: 8px;
        color: var(--text);
    }}
    .host-tag {{
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--muted);
        margin-bottom: 3px;
    }}

    /* Under the Hood Stack Grid */
    .stack-section {{
        margin-top: 42px;
        padding-top: 26px;
        border-top: 1px solid var(--border);
    }}
    .stack-kicker {{
        color: #6366f1;
        font-size: 0.78rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 4px;
    }}
    .stack-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
        gap: 14px;
        margin-top: 14px;
    }}
    .stack-card {{
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 16px;
        padding: 18px 20px;
        box-shadow: {T["shadow"]};
    }}
    .stack-card-title {{
        font-size: 0.96rem;
        font-weight: 700;
        color: var(--heading);
        margin-bottom: 6px;
    }}
    .stack-card-desc {{
        font-size: 0.84rem;
        color: var(--muted);
        line-height: 1.45;
    }}
</style>
""", unsafe_allow_html=True)

# --- HERO HEADER & 10-LANGUAGE BANNER ---
st.markdown("""
<div class="hero-box">
    <div>
        <div class="on-air"><span class="pulse-dot"></span> ON AIR • AI PODCAST STUDIO</div>
        <div class="hero-title">🎙️ PodNote Studio</div>
        <div class="hero-sub">NotebookLM for India — Turn books, lecture PDFs & voice memos into expressive 2-host podcasts, live voice Q&A, and multilingual study cards powered by Sarvam AI.</div>
        <div class="pill-row">
            <span class="pill">🎧 2-Host AI Banter</span>
            <span class="pill">💬 Ask the Hosts (Voice Q&A)</span>
            <span class="pill">🎙️ Saaras STT</span>
            <span class="pill">🌐 10 Indian Languages</span>
        </div>
    </div>
    <div class="eq-wrap" title="Studio Audio Engine">
        <div class="eq-bar"></div>
        <div class="eq-bar"></div>
        <div class="eq-bar"></div>
        <div class="eq-bar"></div>
        <div class="eq-bar"></div>
        <div class="eq-bar"></div>
    </div>
</div>
<div class="lang-strip">
    <span class="lang-strip-label">Supported across English + 10 Indian languages</span>
    <div class="lang-scripts">
        <span>English</span><span>हिन्दी</span><span>ଓଡ଼ିଆ</span><span>বাংলা</span>
        <span>தமிழ்</span><span>తెలుగు</span><span>मराठी</span><span>ಕನ್ನಡ</span>
        <span>മലയാളം</span><span>ગુજરાતી</span><span>ਪੰਜਾਬੀ</span>
    </div>
</div>
""", unsafe_allow_html=True)

H1_VOICE, H2_VOICE, LANG_CODE, H1_NAME, H2_NAME, LANG_DESC = LANG_PRESETS[lang_choice]

# --- HELPERS ---
VALID_TAGS = {"<happy>", "</happy>", "<sad>", "</sad>", "<angry>", "</angry>",
              "<fear>", "</fear>", "<confused>", "</confused>", "<whisper>", "</whisper>",
              "<shout>", "</shout>", "[LAUGH]", "[SIGH]", "[CRY]", "[COUGH]"}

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

def record_single_turn(client, voice, text_line):
    t0 = time.time()
    buf = bytearray()
    for chunk in client.text_to_speech.convert_stream(
        text=text_line,
        language_code=LANG_CODE,
        model="bulbul:v4-pro",
        speaker=voice,
        pace=pace,
        speech_sample_rate=24000,
    ):
        buf.extend(chunk)
    return bytes(buf), round(time.time() - t0, 2)

# --- MAIN TWO-COLUMN LAYOUT ---
left_col, right_col = st.columns([1, 1.2], gap="large")

with left_col:
    st.markdown("### 1. Source Material")
    st.caption("Quick-fill a sample to test in one click:")
    sc1, sc2, sc3 = st.columns(3)
    if sc1.button("📖 Book Chapter", use_container_width=True):
        st.session_state["sample_text"] = SAMPLES["📖 Book Chapter"]
    if sc2.button("⚡ Engineering", use_container_width=True):
        st.session_state["sample_text"] = SAMPLES["⚡ Engineering"]
    if sc3.button("📜 History", use_container_width=True):
        st.session_state["sample_text"] = SAMPLES["📜 History / UPSC"]

    tab1, tab2, tab3 = st.tabs(["📝 Paste Notes", "📄 Upload PDF", "🎙️ Voice Note"])
    raw_notes = ""

    with tab1:
        pasted = st.text_area(
            "Book summary, study notes, or topic:",
            value=st.session_state.get("sample_text", ""),
            height=195,
            placeholder="Paste notes or click a sample button above..."
        )
        if pasted.strip():
            raw_notes = pasted.strip()

    with tab2:
        pdf = st.file_uploader("Drop your book chapter or lecture PDF here", type=["pdf"])
        if pdf:
            reader = PdfReader(pdf)
            raw_notes = "\n".join(p.extract_text() or "" for p in reader.pages[:5]).strip()
            st.success(f"Loaded {len(reader.pages)} page(s).")

    with tab3:
        st.caption("Upload a short voice memo or lecture clip (under 30s) — powered by Sarvam Saaras STT.")
        audio_clip = st.file_uploader("Upload voice note (WAV / MP3 / M4A)", type=["wav", "mp3", "m4a", "ogg"])
        if audio_clip and st.button("🗣️ Transcribe Voice Note (Saaras)", use_container_width=True):
            if not api_key:
                st.error("Paste your Sarvam API Key in the sidebar first.")
            else:
                client = SarvamAI(api_subscription_key=api_key, timeout=90)
                with st.spinner("Transcribing with Saaras..."):
                    try:
                        stt_resp = client.speech_to_text.transcribe(
                            file=(audio_clip.name, audio_clip.getvalue(), audio_clip.type or "audio/wav"),
                            model="saaras:v4",
                            mode="transcribe",
                        )
                        st.session_state["sample_text"] = stt_resp.transcript
                        st.success("Transcribed! Loaded into your notes.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Saaras STT error: {e}")

    if st.button("✨ Step 1: Generate Script & Revision", type="primary", use_container_width=True):
        if not api_key:
            st.error("Paste your Sarvam API Key in the left sidebar first.")
        elif not raw_notes:
            st.warning("Click a sample button, paste notes, upload a PDF, or transcribe a voice note first.")
        else:
            client = SarvamAI(api_subscription_key=api_key, timeout=90)
            with st.spinner("Writing spoken script & study takeaways..."):
                try:
                    script_txt, rev_txt = generate_script_and_revision(client, raw_notes, LANG_DESC, style)
                    st.session_state["source_notes"] = raw_notes
                    st.session_state["script"] = script_txt
                    st.session_state["revision"] = rev_txt
                    st.session_state.pop("translated_revision", None)
                    st.session_state.pop("turn_audios", None)
                    st.session_state.pop("qa_result", None)
                    st.session_state.pop("metrics", None)
                except Exception as e:
                    st.error(f"Script error: {e}")

    if st.session_state.get("revision"):
        st.markdown(f'<div class="revision-card"><h4>🧠 Quick Revision Card</h4>{st.session_state["revision"]}</div>', unsafe_allow_html=True)

        tr_col1, tr_col2 = st.columns([1.5, 1])
        target_lang_label = tr_col1.selectbox("Translate revision card (Mayura):", list(TRANSLATE_LANGS.keys()), label_visibility="collapsed")
        if tr_col2.button("🌐 Translate", use_container_width=True):
            if not api_key:
                st.error("Paste your Sarvam API Key in the sidebar.")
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
                        st.session_state["translated_revision"] = (target_lang_label, tr_resp.translated_text)
                    except Exception as e:
                        st.error(f"Mayura Translate error: {e}")

        if st.session_state.get("translated_revision"):
            lang_lbl, tr_text = st.session_state["translated_revision"]
            st.markdown(f'<div class="revision-card"><h4>🌐 {lang_lbl} Revision (Mayura)</h4>{tr_text}</div>', unsafe_allow_html=True)

with right_col:
    st.markdown("### 2. Studio Script & Audio")
    if "script" in st.session_state:
        edited_script = st.text_area("Edit lines or emotion tags before recording:", value=st.session_state["script"], height=195)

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

        if st.button("🎧 Step 2: Record Studio Podcast", type="primary", use_container_width=True):
            if not api_key:
                st.error("Paste your Sarvam API Key in the left sidebar.")
            elif not turns:
                st.error("No valid HOST1:/HOST2: lines found.")
            else:
                client = SarvamAI(api_subscription_key=api_key, timeout=90)
                progress = st.progress(0, text="Recording in 24kHz...")
                audios, latencies, tags_used = [], [], []
                total_chars = 0
                try:
                    for i, (name, voice, text_line, _) in enumerate(turns):
                        audio_bytes, lat = record_single_turn(client, voice, text_line)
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
            st.markdown(f"""
            <div class="audio-deck">
                <div class="deck-header">
                    <span>🎵 NOW PLAYING • {H1_NAME} & {H2_NAME}</span>
                    <span style="color:#6366f1; font-size:0.78rem;">24kHz • AI-Generated Voice</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            st.audio(full_audio, format="audio/mp3")
            st.download_button("⬇️ Download Full Podcast MP3", full_audio, file_name="podnote_episode.mp3", mime="audio/mp3", use_container_width=True)

            # --- INTERACTIVE "ASK THE HOSTS" VOICE Q&A ---
            st.markdown('<div class="qa-card"><b>💬 Interrupt & Ask the Hosts</b><br><span style="font-size:0.84rem; opacity:0.85;">Confused about a concept? Ask a follow-up question and hear the hosts explain it live.</span></div>', unsafe_allow_html=True)
            qa_col1, qa_col2 = st.columns([3, 1])
            user_q = qa_col1.text_input("Ask a question:", placeholder="e.g., Give me a simple real-life example of this...", label_visibility="collapsed")
            if qa_col2.button("🎙️ Ask", use_container_width=True):
                if not api_key:
                    st.error("Paste your Sarvam API Key in the sidebar.")
                elif not user_q.strip():
                    st.warning("Type a question first.")
                else:
                    client = SarvamAI(api_subscription_key=api_key, timeout=90)
                    with st.spinner(f"{H1_NAME} & {H2_NAME} are answering..."):
                        try:
                            qa_script = generate_host_qa(client, st.session_state.get("source_notes", raw_notes), user_q.strip(), LANG_DESC)
                            qa_turns, qa_audio = [], bytearray()
                            for line in qa_script.splitlines():
                                line = line.strip()
                                if line.upper().startswith("HOST1:"):
                                    c = clean_line(line.split(":", 1)[1])
                                    if c:
                                        b, _ = record_single_turn(client, H1_VOICE, c)
                                        qa_audio.extend(b)
                                        qa_turns.append((H1_NAME, c, "bubble-1"))
                                elif line.upper().startswith("HOST2:"):
                                    c = clean_line(line.split(":", 1)[1])
                                    if c:
                                        b, _ = record_single_turn(client, H2_VOICE, c)
                                        qa_audio.extend(b)
                                        qa_turns.append((H2_NAME, c, "bubble-2"))
                            st.session_state["qa_result"] = (qa_turns, bytes(qa_audio))
                        except Exception as e:
                            st.error(f"Host Q&A error: {e}")

            if st.session_state.get("qa_result"):
                qa_turns, qa_bytes = st.session_state["qa_result"]
                st.audio(qa_bytes, format="audio/mp3")
                for name, txt, css in qa_turns:
                    st.markdown(f'<div class="{css}"><div class="host-tag">{name} (Live Q&A)</div>{txt}</div>', unsafe_allow_html=True)

            with st.expander("🎚️ Interactive Transcript & Per-Line Retake", expanded=False):
                st.caption("Want stronger emotion on a specific line? Click Retake to re-record just that turn.")
                for i, (name, voice, text_line, css_class) in enumerate(turns):
                    if i < len(st.session_state["turn_audios"]):
                        c_txt, c_btn = st.columns([4, 1])
                        c_txt.markdown(f'<div class="{css_class}"><div class="host-tag">{name}</div>{text_line}</div>', unsafe_allow_html=True)
                        if c_btn.button("🔄 Retake", key=f"retake_{i}"):
                            if api_key:
                                client = SarvamAI(api_subscription_key=api_key, timeout=90)
                                with st.spinner(f"Retaking line {i+1}..."):
                                    new_bytes, _ = record_single_turn(client, voice, text_line)
                                    st.session_state["turn_audios"][i] = new_bytes
                                    st.rerun()

            m = st.session_state.get("metrics", {})
            with st.expander("📊 Beta Tester Diagnostics", expanded=False):
                d1, d2, d3, d4 = st.columns(4)
                d1.metric("Total Time", f"{m.get('total_time', 0)}s")
                d2.metric("Avg / Turn", f"{m.get('avg_latency', 0)}s")
                d3.metric("Turns Split", m.get("turns", 0))
                d4.metric("Characters", m.get("chars", 0))
                st.write("**Tags Triggered:**", ", ".join(m.get("tags", [])))
                st.write("**Streaming Config:** `24000 Hz` MP3 • Auto-chunked under 420 chars")
    else:
        st.markdown("""
        <div class="empty-studio">
            <svg width="140" height="44" viewBox="0 0 140 44" fill="none" xmlns="http://www.w3.org/2000/svg">
                <rect x="6" y="16" width="5" height="12" rx="2.5" fill="#6366f1" opacity="0.5"/>
                <rect x="18" y="10" width="5" height="24" rx="2.5" fill="#818cf8" opacity="0.7"/>
                <rect x="30" y="4" width="5" height="36" rx="2.5" fill="#a5b4fc"/>
                <rect x="42" y="12" width="5" height="20" rx="2.5" fill="#c084fc"/>
                <rect x="54" y="6" width="5" height="32" rx="2.5" fill="#e879f9"/>
                <rect x="66" y="2" width="5" height="40" rx="2.5" fill="#f472b6"/>
                <rect x="78" y="9" width="5" height="26" rx="2.5" fill="#fb7185"/>
                <rect x="90" y="14" width="5" height="16" rx="2.5" fill="#fb923c"/>
                <rect x="102" y="7" width="5" height="30" rx="2.5" fill="#f472b6" opacity="0.8"/>
                <rect x="114" y="12" width="5" height="20" rx="2.5" fill="#818cf8" opacity="0.6"/>
                <rect x="126" y="17" width="5" height="10" rx="2.5" fill="#6366f1" opacity="0.4"/>
            </svg>
            <h4>Your Studio Desk Is Ready</h4>
            <p>Pick a sample book chapter, drop a PDF, or transcribe a voice note on the left, then click <b>Generate Script & Revision</b>.</p>
        </div>
        """, unsafe_allow_html=True)

# --- UNDER THE HOOD: SARVAM AI STACK ---
st.markdown("""
<div class="stack-section">
    <div class="stack-kicker">Under the hood</div>
    <h3 style="margin:0;">Four Sarvam AI models powering PodNote Studio</h3>
    <div class="stack-grid">
        <div class="stack-card">
            <div class="stack-card-title">🧠 Sarvam 105B</div>
            <div class="stack-card-desc">Generates natural 2-host banter scripts with emotion cues, Quick Revision Cards, and live Ask-the-Hosts Q&A replies.</div>
        </div>
        <div class="stack-card">
            <div class="stack-card-title">🎧 Bulbul v4 Pro (TTS)</div>
            <div class="stack-card-desc">Streams expressive 24kHz multi-speaker Indian audio with emotion tags, sound reactions, and per-line studio retakes.</div>
        </div>
        <div class="stack-card">
            <div class="stack-card-title">🎙️ Saaras v4 (STT)</div>
            <div class="stack-card-desc">Transcribes uploaded voice memos and lecture audio clips directly into structured study notes.</div>
        </div>
        <div class="stack-card">
            <div class="stack-card-title">🌐 Mayura v1 (Translate)</div>
            <div class="stack-card-desc">Translates Quick Revision Cards into 10 Indian languages using modern-colloquial phrasing for faster retention.</div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)
