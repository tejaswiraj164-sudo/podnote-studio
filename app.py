import io
import re
import time
import zipfile
import httpx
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
    st.session_state["view"] = "landing"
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

# --- TWO DISTINCT DESIGN SYSTEMS ---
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
        "accent_soft": "rgba(99, 102, 241, 0.15)",
        "accent_text": "#a5b4fc",
        "highlight_grad": "linear-gradient(90deg, #818cf8, #f472b6)",
        "tab_shadow": "0 4px 16px rgba(99, 102, 241, 0.35)",
        "b1_bg": "rgba(99, 102, 241, 0.13)",
        "b1_border": "rgba(129, 140, 248, 0.28)",
        "b1_stripe": "#6366f1",
        "b2_bg": "rgba(236, 72, 153, 0.11)",
        "b2_border": "rgba(244, 114, 182, 0.28)",
        "b2_stripe": "#ec4899",
        "success_bg": "rgba(16, 185, 129, 0.13)",
        "success_border": "rgba(16, 185, 129, 0.32)",
        "success_text": "#6ee7b7",
        "card_radius": "20px",
        "shadow": "0 14px 36px rgba(0, 0, 0, 0.45)",
        "logo_bg_1": "#6366f1",
        "logo_bg_2": "#a855f7",
        "bot_btn_bg": "linear-gradient(135deg, #312e81, #4f46e5)",
        "bot_btn_text": "#ffffff",
        "bot_stroke": "#818cf8",
        "bot_glow": "0 8px 24px rgba(99, 102, 241, 0.45)",
        "prism_bg": "rgba(99, 102, 241, 0.10)",
    },
    "Light": {
        "scheme": "light",
        "font_display": "'Fraunces', Georgia, serif",
        "font_body": "'Plus Jakarta Sans', -apple-system, sans-serif",
        "bg": "#faf5ee",
        "bg_pattern": (
            "radial-gradient(ellipse 65% 42% at 10% 0%, rgba(234, 88, 12, 0.10), transparent),"
            "radial-gradient(ellipse 55% 40% at 92% 6%, rgba(15, 118, 110, 0.09), transparent),"
            "radial-gradient(rgba(130, 104, 80, 0.12) 1px, transparent 1px)"
        ),
        "bg_size": "100% 100%, 100% 100%, 26px 26px",
        "sidebar": "#f2eae0",
        "surface": "#ffffff",
        "surface_2": "#f7f1e8",
        "input": "#ffffff",
        "text": "#1c1613",
        "text_body": "#3d332c",
        "muted": "#6e5f54",
        "placeholder": "#9c8d81",
        "border": "#e4d7c7",
        "border_hover": "#c7b49d",
        "accent": "#c2410c",
        "accent_2": "#0f766e",
        "accent_btn": "linear-gradient(135deg, #c2410c, #ea580c)",
        "accent_soft": "#fef3c7",
        "accent_text": "#9a3412",
        "highlight_grad": "linear-gradient(90deg, #c2410c, #0f766e)",
        "tab_shadow": "0 4px 14px rgba(194, 65, 12, 0.28)",
        "b1_bg": "#fff7ed",
        "b1_border": "#fdba74",
        "b1_stripe": "#c2410c",
        "b2_bg": "#f0fdfa",
        "b2_border": "#5eead4",
        "b2_stripe": "#0f766e",
        "success_bg": "#ecfdf5",
        "success_border": "#6ee7b7",
        "success_text": "#065f46",
        "card_radius": "22px",
        "shadow": "0 3px 0 #e4d7c7, 0 12px 28px rgba(28, 22, 19, 0.06)",
        "logo_bg_1": "#c2410c",
        "logo_bg_2": "#d97706",
        "bot_btn_bg": "linear-gradient(135deg, #c2410c, #ea580c)",
        "bot_btn_text": "#ffffff",
        "bot_stroke": "#fed7aa",
        "bot_glow": "0 8px 22px rgba(194, 65, 12, 0.32)",
        "prism_bg": "#fffbeb",
    },
}

T = THEMES[st.session_state["theme_mode"]]
IS_DARK = st.session_state["theme_mode"] == "Dark"
IS_LANDING = st.session_state["view"] == "landing"

# --- SINGLE-LINE SVG ASSETS (NEVER RENDER AS CODE BLOCKS) ---
BRAND_SVG = (
    f'<svg width="36" height="36" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">'
    f'<defs><linearGradient id="pnGrad" x1="0" y1="0" x2="36" y2="36" gradientUnits="userSpaceOnUse">'
    f'<stop stop-color="{T["logo_bg_1"]}"/><stop offset="1" stop-color="{T["logo_bg_2"]}"/>'
    f'</linearGradient></defs>'
    f'<rect width="36" height="36" rx="11" fill="url(#pnGrad)"/>'
    f'<rect x="9" y="15" width="3" height="8" rx="1.5" fill="#FFFFFF" opacity="0.85"/>'
    f'<rect x="14" y="10" width="3" height="16" rx="1.5" fill="#FFFFFF"/>'
    f'<rect x="19" y="13" width="3" height="11" rx="1.5" fill="#FFFFFF" opacity="0.92"/>'
    f'<rect x="24" y="16" width="3" height="6" rx="1.5" fill="#FFFFFF" opacity="0.8"/>'
    f'</svg>'
)

if IS_DARK:
    HERO_ART_SVG = (
        '<svg viewBox="0 0 460 220" width="100%" height="100%" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<defs>'
        '<linearGradient id="bgD" x1="0" y1="0" x2="460" y2="220" gradientUnits="userSpaceOnUse">'
        '<stop stop-color="#171933"/><stop offset="0.55" stop-color="#121324"/><stop offset="1" stop-color="#22132b"/>'
        '</linearGradient>'
        '<linearGradient id="waveD" x1="70" y1="110" x2="390" y2="110" gradientUnits="userSpaceOnUse">'
        '<stop stop-color="#6366f1"/><stop offset="0.5" stop-color="#a855f7"/><stop offset="1" stop-color="#ec4899"/>'
        '</linearGradient>'
        '<radialGradient id="orbD1" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(115 55) rotate(45) scale(110)">'
        '<stop stop-color="#6366f1" stop-opacity="0.35"/><stop offset="1" stop-color="#6366f1" stop-opacity="0"/>'
        '</radialGradient>'
        '<radialGradient id="orbD2" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(360 165) rotate(45) scale(115)">'
        '<stop stop-color="#ec4899" stop-opacity="0.28"/><stop offset="1" stop-color="#ec4899" stop-opacity="0"/>'
        '</radialGradient>'
        '</defs>'
        '<rect width="460" height="220" rx="16" fill="url(#bgD)"/>'
        '<rect width="460" height="220" rx="16" fill="url(#orbD1)"/>'
        '<rect width="460" height="220" rx="16" fill="url(#orbD2)"/>'
        '<circle cx="230" cy="108" r="78" stroke="#818cf8" stroke-opacity="0.16" stroke-width="1.2" stroke-dasharray="4 6"/>'
        '<circle cx="230" cy="108" r="54" stroke="#f472b6" stroke-opacity="0.2" stroke-width="1.2"/>'
        '<path d="M52 110 C82 110, 92 66, 120 66 C148 66, 154 146, 182 146 C206 146, 214 54, 230 54 C246 54, 254 146, 278 146 C306 146, 312 66, 340 66 C368 66, 378 110, 408 110" stroke="url(#waveD)" stroke-width="3.5" stroke-linecap="round" opacity="0.88"/>'
        '<path d="M72 110 C98 110, 110 86, 134 86 C158 86, 166 130, 192 130 C212 130, 218 82, 230 82 C242 82, 248 130, 268 130 C294 130, 302 86, 326 86 C350 86, 362 110, 388 110" stroke="#c4b5fd" stroke-width="1.6" stroke-linecap="round" opacity="0.45"/>'
        '<g transform="translate(168 124)">'
        '<path d="M62 12 C42 2, 18 2, 4 10 L4 54 C18 46, 42 46, 62 56 Z" fill="#1e2242" stroke="#818cf8" stroke-width="1.8"/>'
        '<path d="M62 12 C82 2, 106 2, 120 10 L120 54 C106 46, 82 46, 62 56 Z" fill="#231c3d" stroke="#f472b6" stroke-width="1.8"/>'
        '<line x1="18" y1="22" x2="48" y2="25" stroke="#a5b4fc" stroke-width="2" stroke-linecap="round" opacity="0.7"/>'
        '<line x1="18" y1="33" x2="46" y2="36" stroke="#a5b4fc" stroke-width="2" stroke-linecap="round" opacity="0.45"/>'
        '<line x1="76" y1="25" x2="106" y2="22" stroke="#f9a8d4" stroke-width="2" stroke-linecap="round" opacity="0.7"/>'
        '<line x1="78" y1="36" x2="106" y2="33" stroke="#f9a8d4" stroke-width="2" stroke-linecap="round" opacity="0.45"/>'
        '</g>'
        '<g transform="translate(212 48)">'
        '<rect x="6" y="4" width="24" height="40" rx="12" fill="url(#waveD)"/>'
        '<line x1="12" y1="16" x2="24" y2="16" stroke="#ffffff" stroke-width="1.8" stroke-linecap="round" opacity="0.75"/>'
        '<line x1="12" y1="24" x2="24" y2="24" stroke="#ffffff" stroke-width="1.8" stroke-linecap="round" opacity="0.75"/>'
        '<path d="M1 26 C1 36, 8 44, 18 44 C28 44, 35 36, 35 26" stroke="#e2e8f0" stroke-width="2.2" stroke-linecap="round"/>'
        '<line x1="18" y1="44" x2="18" y2="54" stroke="#e2e8f0" stroke-width="2.2" stroke-linecap="round"/>'
        '</g>'
        '<rect x="22" y="20" width="116" height="26" rx="13" fill="#0d0f1f" fill-opacity="0.82" stroke="#3730a3"/>'
        '<circle cx="36" cy="33" r="4" fill="#22c55e"/>'
        '<text x="47" y="37" fill="#e2e8f0" font-family="Inter, sans-serif" font-size="10.5" font-weight="700">ON AIR • 24kHz</text>'
        '<rect x="336" y="20" width="102" height="26" rx="13" fill="#0d0f1f" fill-opacity="0.82" stroke="#831843"/>'
        '<text x="351" y="37" fill="#f9a8d4" font-family="Inter, sans-serif" font-size="10.5" font-weight="700">2 AI HOSTS</text>'
        '</svg>'
    )
else:
    HERO_ART_SVG = (
        '<svg viewBox="0 0 460 220" width="100%" height="100%" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<defs>'
        '<linearGradient id="bgL" x1="0" y1="0" x2="460" y2="220" gradientUnits="userSpaceOnUse">'
        '<stop stop-color="#fff8ee"/><stop offset="0.55" stop-color="#f9efe1"/><stop offset="1" stop-color="#eef7f5"/>'
        '</linearGradient>'
        '<linearGradient id="waveL" x1="60" y1="110" x2="400" y2="110" gradientUnits="userSpaceOnUse">'
        '<stop stop-color="#c2410c"/><stop offset="0.55" stop-color="#d97706"/><stop offset="1" stop-color="#0f766e"/>'
        '</linearGradient>'
        '<radialGradient id="orbL1" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(105 45) rotate(45) scale(125)">'
        '<stop stop-color="#fb923c" stop-opacity="0.22"/><stop offset="1" stop-color="#fb923c" stop-opacity="0"/>'
        '</radialGradient>'
        '<radialGradient id="orbL2" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(370 170) rotate(45) scale(120)">'
        '<stop stop-color="#14b8a6" stop-opacity="0.18"/><stop offset="1" stop-color="#14b8a6" stop-opacity="0"/>'
        '</radialGradient>'
        '</defs>'
        '<rect width="460" height="220" rx="16" fill="url(#bgL)"/>'
        '<rect width="460" height="220" rx="16" fill="url(#orbL1)"/>'
        '<rect width="460" height="220" rx="16" fill="url(#orbL2)"/>'
        '<circle cx="230" cy="108" r="78" stroke="#c2410c" stroke-opacity="0.18" stroke-width="1.2" stroke-dasharray="4 6"/>'
        '<circle cx="230" cy="108" r="54" stroke="#0f766e" stroke-opacity="0.22" stroke-width="1.2"/>'
        '<path d="M52 110 C82 110, 92 66, 120 66 C148 66, 154 146, 182 146 C206 146, 214 54, 230 54 C246 54, 254 146, 278 146 C306 146, 312 66, 340 66 C368 66, 378 110, 408 110" stroke="url(#waveL)" stroke-width="3.5" stroke-linecap="round" opacity="0.88"/>'
        '<path d="M72 110 C98 110, 110 86, 134 86 C158 86, 166 130, 192 130 C212 130, 218 82, 230 82 C242 82, 248 130, 268 130 C294 130, 302 86, 326 86 C350 86, 362 110, 388 110" stroke="#0f766e" stroke-width="1.5" stroke-linecap="round" opacity="0.38"/>'
        '<g transform="translate(168 124)">'
        '<path d="M62 12 C42 2, 18 2, 4 10 L4 54 C18 46, 42 46, 62 56 Z" fill="#ffffff" stroke="#c2410c" stroke-width="1.8"/>'
        '<path d="M62 12 C82 2, 106 2, 120 10 L120 54 C106 46, 82 46, 62 56 Z" fill="#fffdf9" stroke="#0f766e" stroke-width="1.8"/>'
        '<path d="M98 7 L106 7 L106 24 L102 20 L98 24 Z" fill="#c2410c"/>'
        '<line x1="18" y1="22" x2="48" y2="25" stroke="#c2410c" stroke-width="2" stroke-linecap="round" opacity="0.55"/>'
        '<line x1="18" y1="33" x2="46" y2="36" stroke="#c2410c" stroke-width="2" stroke-linecap="round" opacity="0.32"/>'
        '<line x1="76" y1="28" x2="104" y2="26" stroke="#0f766e" stroke-width="2" stroke-linecap="round" opacity="0.55"/>'
        '<line x1="78" y1="38" x2="104" y2="36" stroke="#0f766e" stroke-width="2" stroke-linecap="round" opacity="0.32"/>'
        '</g>'
        '<g transform="translate(212 48)">'
        '<rect x="6" y="4" width="24" height="40" rx="12" fill="url(#waveL)"/>'
        '<line x1="12" y1="16" x2="24" y2="16" stroke="#ffffff" stroke-width="1.8" stroke-linecap="round" opacity="0.8"/>'
        '<line x1="12" y1="24" x2="24" y2="24" stroke="#ffffff" stroke-width="1.8" stroke-linecap="round" opacity="0.8"/>'
        '<path d="M1 26 C1 36, 8 44, 18 44 C28 44, 35 36, 35 26" stroke="#443c36" stroke-width="2.2" stroke-linecap="round"/>'
        '<line x1="18" y1="44" x2="18" y2="54" stroke="#443c36" stroke-width="2.2" stroke-linecap="round"/>'
        '</g>'
        '<rect x="22" y="20" width="122" height="26" rx="13" fill="#ffffff" fill-opacity="0.92" stroke="#e4d7c7"/>'
        '<circle cx="36" cy="33" r="4" fill="#0f766e"/>'
        '<text x="46" y="37" fill="#1c1613" font-family="Plus Jakarta Sans, sans-serif" font-size="10.2" font-weight="700">BOOK CLUB • 24kHz</text>'
        '<rect x="336" y="20" width="102" height="26" rx="13" fill="#ffffff" fill-opacity="0.92" stroke="#fed7aa"/>'
        '<text x="351" y="37" fill="#9a3412" font-family="Plus Jakarta Sans, sans-serif" font-size="10.2" font-weight="700">2 AI HOSTS</text>'
        '</svg>'
    )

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

# --- COMPLETE THEME-SAFE CSS ---
st.markdown(
    f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700;9..144,800&family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@600;700&display=swap');

:root, html, body, .stApp {{
    color-scheme: {T["scheme"]} !important;
    font-family: {T["font_body"]} !important;
}}

.stDeployButton, footer, #MainMenu {{ visibility: hidden !important; }}

/* TOP-RIGHT STREAMLIT TOOLBAR & SIDEBAR COLLAPSE ICONS */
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
header[data-testid="stHeader"] svg path,
[data-testid="stToolbar"] svg,
[data-testid="stToolbar"] svg path,
[data-testid="stSidebarCollapseButton"] svg,
[data-testid="stSidebarCollapseButton"] svg path,
[data-testid="collapsedControl"] svg,
[data-testid="collapsedControl"] svg path {{
    color: {T["text"]} !important;
    fill: {T["text"]} !important;
}}

.stApp, [data-testid="stAppViewContainer"] {{
    background-color: {T["bg"]} !important;
    background-image: {T["bg_pattern"]} !important;
    background-size: {T["bg_size"]} !important;
    color: {T["text"]} !important;
}}

.block-container {{
    padding-top: 1.5rem !important;
    padding-bottom: 6rem !important;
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

/* TEXT INPUTS, PASSWORD WRAPPERS & TEXTAREAS */
[data-testid="stTextInput"] [data-testid="stTextInputRootElement"],
[data-testid="stTextInput"] div[data-baseweb="input"],
[data-testid="stTextInput"] div[data-baseweb="base-input"],
[data-testid="stTextInput"] div[data-baseweb="input"] > div,
[data-testid="stTextArea"] div[data-baseweb="textarea"],
[data-testid="stTextArea"] div[data-baseweb="base-input"] {{
    background-color: {T["input"]} !important;
    border-color: {T["border"]} !important;
    border-radius: 12px !important;
    color: {T["text"]} !important;
}}
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {{
    background-color: {T["input"]} !important;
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
[data-testid="stTextInput"] button {{
    background-color: {T["input"]} !important;
    color: {T["muted"]} !important;
    border: none !important;
}}
[data-testid="stTextInput"] button svg,
[data-testid="stTextInput"] button svg path {{
    fill: {T["muted"]} !important;
    color: {T["muted"]} !important;
}}

/* SELECTBOX & DROPDOWN MENUS */
[data-testid="stSelectbox"] div[data-baseweb="select"],
[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
[data-testid="stSelectbox"] div[data-baseweb="select"] > div > div,
[data-testid="stSelectbox"] div[data-baseweb="select"] input {{
    background-color: {T["input"]} !important;
    color: {T["text"]} !important;
    -webkit-text-fill-color: {T["text"]} !important;
    border-color: {T["border"]} !important;
    border-radius: 12px !important;
}}
[data-testid="stSelectbox"] div[data-baseweb="select"] span,
[data-testid="stSelectbox"] div[data-baseweb="select"] div,
[data-testid="stSelectbox"] div[data-baseweb="select"] svg,
[data-testid="stSelectbox"] div[data-baseweb="select"] svg path {{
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

/* MODERN FLOATING GRADIENT PILL TABS (NO BOXES OR RED UNDERLINE) */
.stTabs [data-baseweb="tab-list"] {{
    background-color: {T["surface"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 16px !important;
    padding: 6px !important;
    gap: 8px !important;
    margin-bottom: 18px !important;
    box-shadow: {T["shadow"]} !important;
    width: fit-content !important;
    max-width: 100% !important;
    overflow-x: auto !important;
}}
.stTabs [data-baseweb="tab"] {{
    background: transparent !important;
    border: none !important;
    border-bottom: none !important;
    border-radius: 12px !important;
    padding: 9px 18px !important;
    margin: 0 !important;
    height: auto !important;
    transition: all 0.2s cubic-bezier(0.22, 1, 0.36, 1) !important;
    outline: none !important;
    box-shadow: none !important;
}}
.stTabs [data-baseweb="tab"]:hover {{
    background-color: {T["surface_2"]} !important;
}}
.stTabs [data-baseweb="tab"] p {{
    color: {T["muted"]} !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    transition: color 0.18s ease !important;
}}
.stTabs [data-baseweb="tab"]:hover p {{
    color: {T["text"]} !important;
}}
.stTabs [data-baseweb="tab"][aria-selected="true"] {{
    background: {T["accent_btn"]} !important;
    border: none !important;
    border-bottom: none !important;
    box-shadow: {T["tab_shadow"]} !important;
    transform: translateY(-0.5px);
}}
.stTabs [data-baseweb="tab"][aria-selected="true"] p,
.stTabs [data-baseweb="tab"][aria-selected="true"] span {{
    color: #ffffff !important;
    font-weight: 700 !important;
}}
.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {{
    display: none !important;
    height: 0 !important;
    background: transparent !important;
}}

/* REAL WORKING FLOATING PODBOT BUTTON & CHAT POPOVER */
div[data-testid="stPopover"] {{
    position: fixed !important;
    bottom: 62px !important;
    right: 20px !important;
    z-index: 99999 !important;
    width: auto !important;
}}
div[data-testid="stPopover"] button,
button[data-testid="stPopoverButton"] {{
    background: {T["bot_btn_bg"]} !important;
    color: {T["bot_btn_text"]} !important;
    border: 2px solid {T["bot_stroke"]} !important;
    border-radius: 999px !important;
    padding: 0.55rem 1.2rem !important;
    min-height: 46px !important;
    width: auto !important;
    font-weight: 700 !important;
    box-shadow: {T["bot_glow"]} !important;
    transition: transform 0.18s ease, filter 0.18s ease !important;
    animation: podfloat 3.2s ease-in-out infinite;
}}
div[data-testid="stPopover"] button:hover,
button[data-testid="stPopoverButton"]:hover {{
    transform: translateY(-2px) !important;
    filter: brightness(1.07) !important;
    animation: none !important;
}}
div[data-testid="stPopover"] button p,
div[data-testid="stPopover"] button span,
div[data-testid="stPopover"] button div,
button[data-testid="stPopoverButton"] p,
button[data-testid="stPopoverButton"] span {{
    color: {T["bot_btn_text"]} !important;
    font-weight: 700 !important;
}}
div[data-testid="stPopover"] button svg,
div[data-testid="stPopover"] button svg path,
button[data-testid="stPopoverButton"] svg,
button[data-testid="stPopoverButton"] svg path {{
    color: {T["bot_btn_text"]} !important;
    fill: {T["bot_btn_text"]} !important;
}}
[data-testid="stPopoverBody"] {{
    background-color: {T["surface"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 18px !important;
    color: {T["text"]} !important;
    box-shadow: {T["shadow"]} !important;
    min-width: 320px !important;
    max-width: 380px !important;
}}
[data-testid="stPopoverBody"] [data-testid="stMarkdownContainer"] p,
[data-testid="stPopoverBody"] [data-testid="stCheckbox"] label p {{
    color: {T["text"]} !important;
}}
[data-testid="stPopoverBody"] div.stButton > button[kind="primary"] p {{
    color: #ffffff !important;
}}
@keyframes podfloat {{
    0%, 100% {{ transform: translateY(0px); }}
    50% {{ transform: translateY(-5px); }}
}}

/* SLIDER & FILE UPLOADER */
div[data-testid="stSlider"] [role="slider"] {{
    background-color: {T["accent"]} !important;
    border: 2px solid #ffffff !important;
}}
div[data-testid="stSlider"] [data-testid="stThumbValue"] {{
    color: {T["accent"]} !important;
    font-weight: 700 !important;
}}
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
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.15) !important;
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

/* EXPANDERS & METRICS */
[data-testid="stExpander"] {{
    background-color: {T["surface"]} !important;
    border: 1px solid {T["border"]} !important;
    border-radius: 14px !important;
}}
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
hr {{ border-color: {T["border"]} !important; }}

/* --- BRAND & LANDING GRAPHICS --- */
.brand-row {{
    display: flex;
    align-items: center;
    gap: 11px;
}}
.brand-name {{
    font-family: {T["font_display"]};
    font-size: 1.2rem;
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
    font-size: 3.2rem;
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
    font-size: 1.03rem;
    line-height: 1.62;
    color: {T["muted"]};
    margin-bottom: 24px;
    max-width: 530px;
}}

/* NEW VISUAL HERO CARD (CLEAN ARTWORK + AUDIO DOCK) */
.hero-visual-card {{
    background: {T["surface"]};
    border: 1px solid {T["border"]};
    border-radius: {T["card_radius"]};
    padding: 16px;
    box-shadow: {T["shadow"]};
}}
.hero-art-frame {{
    border-radius: 15px;
    overflow: hidden;
    border: 1px solid {T["border"]};
    line-height: 0;
}}
.player-dock {{
    background: {T["surface_2"]};
    border: 1px solid {T["border"]};
    border-radius: 14px;
    padding: 13px 15px;
    margin-top: 12px;
}}
.player-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
}}
.player-left {{
    display: flex;
    align-items: center;
    gap: 11px;
}}
.play-circle {{
    width: 36px;
    height: 36px;
    border-radius: 50%;
    background: {T["accent_btn"]};
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    box-shadow: {T["tab_shadow"]};
}}
.ep-title {{
    font-family: {T["font_display"]};
    font-size: 0.94rem;
    font-weight: 700;
    color: {T["text"]};
    line-height: 1.2;
}}
.ep-meta {{
    font-size: 0.74rem;
    color: {T["muted"]};
    margin-top: 2px;
}}
.eq-mini {{
    display: inline-flex;
    align-items: flex-end;
    gap: 3px;
    height: 18px;
}}
.eq-mini span {{
    width: 3px;
    border-radius: 3px;
    background: {T["accent"]};
    animation: eqb 1.1s ease-in-out infinite;
}}
.eq-mini span:nth-child(1) {{ height: 7px; animation-delay: 0s; }}
.eq-mini span:nth-child(2) {{ height: 16px; animation-delay: 0.14s; }}
.eq-mini span:nth-child(3) {{ height: 11px; animation-delay: 0.28s; }}
.eq-mini span:nth-child(4) {{ height: 18px; animation-delay: 0.42s; }}
.eq-mini span:nth-child(5) {{ height: 9px; animation-delay: 0.56s; }}
@keyframes eqb {{
    0%, 100% {{ transform: scaleY(0.45); }}
    50% {{ transform: scaleY(1); }}
}}
.scrub-wrap {{
    display: flex;
    align-items: center;
    gap: 10px;
    margin-top: 11px;
    font-size: 0.71rem;
    font-weight: 600;
    color: {T["muted"]};
}}
.scrub-track {{
    flex: 1;
    height: 5px;
    border-radius: 999px;
    background: {T["border"]};
    overflow: hidden;
}}
.scrub-fill {{
    width: 58%;
    height: 100%;
    border-radius: 999px;
    background: {T["highlight_grad"]};
}}
.mini-chips {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 8px;
    margin-top: 11px;
}}
.mini-chip {{
    flex: 1;
    min-width: 110px;
    text-align: center;
    font-size: 0.74rem;
    font-weight: 600;
    color: {T["text_body"]};
    background: {T["surface_2"]};
    border: 1px solid {T["border"]};
    border-radius: 10px;
    padding: 6px 8px;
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
    grid-template-columns: repeat(auto-fit, minmax(225px, 1fr));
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
    font-size: 1.02rem;
    font-weight: 700;
    color: {T["text"]};
    margin-bottom: 6px;
}}
.card-desc {{
    font-size: 0.85rem;
    line-height: 1.55;
    color: {T["muted"]};
}}
.prism-box {{
    background: {T["prism_bg"]};
    border: 1px solid {T["border"]};
    border-left: 3.5px solid {T["accent"]};
    border-radius: 14px;
    padding: 13px 16px;
    margin-top: 12px;
    font-size: 0.87rem;
    color: {T["text"]};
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
</style>""",
    unsafe_allow_html=True,
)

# --- PRESETS, ENGINES & LANGUAGES ---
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

SCRIPT_ENGINES = {
    "Sarvam 105B Conversations (Native)": ("sdk", "sarvam-105b-conversations"),
    "Token Factory • DeepSeek V4.1 Flash": ("token_factory", "deepseekv4.1-flash-1214"),
    "Token Factory • GLM-5.3 Flash": ("token_factory", "glm5.3-flash"),
    "Token Factory • Gemma 4 31B": ("token_factory", "gemma4"),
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

# --- HELPER FUNCTIONS & ALL 8 SARVAM AI PRODUCT INTEGRATIONS ---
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

def call_chat_engine(api_key, messages, engine_label="Sarvam 105B Conversations (Native)", temperature=0.75):
    mode, model_id = SCRIPT_ENGINES.get(engine_label, ("sdk", "sarvam-105b-conversations"))
    if mode == "token_factory":
        try:
            r = httpx.post(
                "https://api.sarvam.ai/v2/chat/completions",
                headers={"api-subscription-key": api_key, "Content-Type": "application/json"},
                json={"model": model_id, "messages": messages, "temperature": temperature, "max_tokens": 1200},
                timeout=60.0,
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip(), f"Token Factory ({model_id})"
        except Exception:
            pass
    client = SarvamAI(api_subscription_key=api_key, timeout=90)
    resp = client.chat.completions(
        model="sarvam-105b-conversations",
        messages=messages,
        temperature=temperature,
    )
    return resp.choices[0].message.content.strip(), "Sarvam 105B Conversations"

def call_sarvam_prism(api_key, state_text, questions):
    r = httpx.post(
        "https://api.sarvam.ai/v2/systemone",
        headers={"api-subscription-key": api_key, "Content-Type": "application/json"},
        json={"model": "sarvam-prism", "state": state_text[:6000], "questions": questions},
        timeout=45.0,
    )
    r.raise_for_status()
    return r.json().get("answers", {})

def call_sarvam_dictate(api_key, filename, file_bytes, mime_type):
    r = httpx.post(
        "https://api.sarvam.ai/v2/dictate",
        headers={"api-subscription-key": api_key},
        files={"file": (filename, file_bytes, mime_type or "audio/wav")},
        data={"mode": "codemix"},
        timeout=60.0,
    )
    r.raise_for_status()
    data = r.json()
    return data.get("text") or data.get("transcript") or (data.get("output", {}) or {}).get("text", "")

def call_sarvam_doc_ai(api_key, filename, file_bytes, language="en-IN"):
    headers = {"api-subscription-key": api_key}
    r = httpx.post(
        "https://api.sarvam.ai/doc-ai/v1/job/parse",
        headers=headers,
        files={"file": (filename, file_bytes, "application/pdf")},
        data={"language": language, "output_format": "md"},
        timeout=45.0,
    )
    r.raise_for_status()
    job_id = r.json().get("job_id")
    if not job_id:
        raise ValueError("No job_id returned from Document AI")

    terminal = {"completed", "partially_completed", "failed", "rejected"}
    status = "pending"
    for _ in range(18):
        time.sleep(1.5)
        sr = httpx.get(f"https://api.sarvam.ai/doc-ai/v1/job/{job_id}/status", headers=headers, timeout=20.0)
        sr.raise_for_status()
        status = sr.json().get("status", "")
        if status in terminal:
            break

    if status not in ("completed", "partially_completed"):
        raise RuntimeError(f"Document AI job ended with status: {status}")

    dr = httpx.get(f"https://api.sarvam.ai/doc-ai/v1/job/{job_id}/download-url", headers=headers, timeout=20.0)
    dr.raise_for_status()
    dl_data = dr.json()
    dl_url = dl_data.get("download_url") or dl_data.get("url")
    if not dl_url:
        res = httpx.get(f"https://api.sarvam.ai/doc-ai/v1/job/{job_id}/results", headers=headers, timeout=20.0)
        res.raise_for_status()
        return str(res.json())[:6000]

    file_resp = httpx.get(dl_url, timeout=45.0)
    file_resp.raise_for_status()
    raw_bytes = file_resp.content
    if zipfile.is_zipfile(io.BytesIO(raw_bytes)):
        parts = []
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            for name in sorted(zf.namelist()):
                if name.endswith((".md", ".txt")):
                    parts.append(zf.read(name).decode("utf-8", errors="ignore"))
        return "\n\n".join(parts).strip()
    return raw_bytes.decode("utf-8", errors="ignore").strip()

def generate_script_and_revision(api_key, notes_text, lang_desc, vibe, engine_label):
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

    raw, used_engine = call_chat_engine(api_key, [{"role": "user", "content": prompt}], engine_label, 0.75)
    if "---REVISION---" in raw:
        script_part, rev_part = raw.split("---REVISION---", 1)
    else:
        script_part, rev_part = raw, ""
    return script_part.replace("---SCRIPT---", "").strip(), rev_part.strip(), used_engine

def generate_host_qa(api_key, notes_text, question, lang_desc, engine_label):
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

    raw, _ = call_chat_engine(api_key, [{"role": "user", "content": prompt}], engine_label, 0.7)
    return raw

def ask_podbot(api_key, user_msg, context_notes):
    sys_msg = (
        "You are PodBot, a sharp, friendly Indian AI study companion inside PodNote Studio. "
        "Keep answers concise (2-3 crisp sentences), practical, and easy to remember. "
        "If study notes are provided, ground your answer in them."
    )
    content = f"Current study notes:\n{context_notes[:1800]}\n\nStudent asks: {user_msg}" if context_notes else user_msg
    reply, _ = call_chat_engine(
        api_key,
        [{"role": "system", "content": sys_msg}, {"role": "user", "content": content}],
        "Sarvam 105B Conversations (Native)",
        0.7,
    )
    return reply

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

def render_floating_podbot(active_api_key, voice_speaker="shubh_enhi_companion", lang_code="en-IN"):
    container = st.popover("🤖 PodBot", use_container_width=False) if hasattr(st, "popover") else st.expander("🤖 PodBot")
    with container:
        st.markdown("**🤖 PodBot Study Companion**")
        st.caption("Powered by Sarvam 105B + Bulbul v4 Pro")
        for msg in st.session_state["bot_messages"][-4:]:
            css = "bubble-1" if msg["role"] == "bot" else "bubble-2"
            lbl = "PodBot" if msg["role"] == "bot" else "You"
            st.markdown(f'<div class="{css}"><div class="host-tag">{lbl}</div>{msg["text"]}</div>', unsafe_allow_html=True)
            if msg.get("audio"):
                st.audio(msg["audio"], format="audio/mp3")

        speak_back = st.checkbox("🔊 Speak reply aloud (Bulbul)", value=True, key=f"bot_tts_{st.session_state['view']}")
        bot_q = st.text_input("Ask PodBot", placeholder="e.g., Give me a 1-line mnemonic...", key=f"bot_in_{st.session_state['view']}", label_visibility="collapsed")
        b_c1, b_c2 = st.columns([2, 1])
        if b_c1.button("Send", type="primary", key=f"bot_send_{st.session_state['view']}", use_container_width=True):
            if not active_api_key:
                st.error("Connect your Sarvam API key in Studio Settings first.")
            elif bot_q.strip():
                st.session_state["bot_messages"].append({"role": "user", "text": bot_q.strip(), "audio": None})
                with st.spinner("PodBot is thinking..."):
                    try:
                        reply = ask_podbot(active_api_key, bot_q.strip(), st.session_state.get("source_notes", st.session_state.get("sample_text", "")))
                        audio_out = None
                        if speak_back:
                            client = SarvamAI(api_subscription_key=active_api_key, timeout=90)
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
    nav_l, nav_sp, nav_theme, nav_cta = st.columns([3.8, 3.8, 1.6, 1.8], vertical_alignment="center")
    with nav_l:
        st.markdown(
            f'<div class="brand-row">{BRAND_SVG}<span class="brand-name">PodNote Studio</span><span class="brand-badge">8 Sarvam Products</span></div>',
            unsafe_allow_html=True,
        )
    with nav_theme:
        mode_lbl = "☀️ Paper Light" if IS_DARK else "🌙 Studio Dark"
        st.button(mode_lbl, key="nav_theme_landing", on_click=toggle_theme, use_container_width=True)
    with nav_cta:
        if st.button("Open Studio →", key="nav_launch", type="primary", use_container_width=True):
            st.session_state["view"] = "studio"
            st.rerun()

    st.markdown("<div style='height: 26px;'></div>", unsafe_allow_html=True)

    # Hero Split Layout
    hero_l, hero_r = st.columns([1.1, 1.05], gap="large", vertical_alignment="center")
    with hero_l:
        kicker_txt = (
            "NotebookLM for India • 8 Sarvam AI Products"
            if IS_DARK
            else "Paper Atelier Edition • Indian Audio Book Club"
        )
        st.markdown(
            f'<div class="hero-kicker"><span class="pulse-dot"></span> {kicker_txt}</div>'
            f'<div class="landing-h1">Listen, understand, and remember in <span>your own language.</span></div>'
            f'<div class="landing-sub">Turn dense book chapters, scanned PDFs, and spoken notes into expressive 2-host podcasts, Prism mastery checks, and 1-click revision cards across English and 10 Indian languages.</div>',
            unsafe_allow_html=True,
        )
        cta1, cta2, _ = st.columns([1.15, 1.25, 0.8])
        if cta1.button("🚀 Launch Studio →", key="hero_launch", type="primary", use_container_width=True):
            st.session_state["view"] = "studio"
            st.rerun()
        if cta2.button("📖 Try Book Sample", key="hero_sample", use_container_width=True):
            st.session_state["sample_text"] = SAMPLES["📖 Book Chapter"]
            st.session_state["view"] = "studio"
            st.rerun()

    with hero_r:
        play_svg = '<svg width="13" height="14" viewBox="0 0 13 14" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M2 1.8L11.5 7L2 12.2V1.8Z" fill="#FFFFFF"/></svg>'
        st.markdown(
            f'<div class="hero-visual-card">'
            f'<div class="hero-art-frame">{HERO_ART_SVG}</div>'
            f'<div class="player-dock">'
            f'<div class="player-top">'
            f'<div class="player-left">'
            f'<div class="play-circle">{play_svg}</div>'
            f'<div><div class="ep-title">Atomic Habits — Ch. 1</div><div class="ep-meta">Shubh &amp; Ishita • Hinglish • 24kHz Bulbul</div></div>'
            f'</div>'
            f'<span class="eq-mini"><span></span><span></span><span></span><span></span><span></span></span>'
            f'</div>'
            f'<div class="scrub-wrap"><span>01:14</span><div class="scrub-track"><div class="scrub-fill"></div></div><span>02:30</span></div>'
            f'</div>'
            f'<div class="mini-chips">'
            f'<div class="mini-chip">🎯 Prism Mastery</div>'
            f'<div class="mini-chip">🔄 Per-Line Retake</div>'
            f'<div class="mini-chip">🌐 10 Languages</div>'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

    # 11-Language Native Script Strip
    st.markdown(
        '<div class="lang-strip">'
        '<span class="lang-strip-lbl">Supported across English + 10 Indian languages</span>'
        '<div class="lang-scripts">'
        '<span>English</span><span>हिन्दी</span><span>ଓଡ଼ିଆ</span><span>বাংলা</span>'
        '<span>தமிழ்</span><span>తెలుగు</span><span>मराठी</span><span>ಕನ್ನಡ</span>'
        '<span>മലയാളം</span><span>ગુજરાતી</span><span>ਪੰਜਾਬੀ</span>'
        '</div></div>',
        unsafe_allow_html=True,
    )

    # 3-Column Workflow
    st.markdown(
        '<div class="sec-kicker">Workflow</div>'
        '<div class="sec-title">One calm studio for reading, listening, and retention</div>'
        '<div class="card-grid-3">'
        '<div class="clean-card"><div class="card-icon">📄</div><div class="card-title">1. Import books, PDFs &amp; clean voice</div><div class="card-desc">Paste chapters, parse scanned PDFs with Document AI, or dictate filler-free voice notes via Sarvam Dictate &amp; Saaras v4.</div></div>'
        '<div class="clean-card"><div class="card-icon">🎧</div><div class="card-title">2. Record expressive 2-host banter</div><div class="card-desc">Switch between Sarvam 105B and Token Factory open-weight engines, then stream 24kHz Bulbul voices with per-line retakes.</div></div>'
        '<div class="clean-card"><div class="card-icon">🎯</div><div class="card-title">3. Test mastery &amp; revise in 10 languages</div><div class="card-desc">Grade your understanding with Sarvam Prism, interrupt hosts with voice Q&amp;A, and translate cards with Mayura &amp; Sarvam Translate.</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    # Under the Hood: All 8 Sarvam AI Products
    st.markdown(
        '<div class="sec-kicker">Under the hood</div>'
        '<div class="sec-title">Eight Sarvam AI products powering PodNote Studio</div>'
        '<div class="card-grid-4">'
        '<div class="clean-card"><div class="card-title">🧠 Sarvam 105B</div><div class="card-desc">Writes expressive 2-host banter scripts, Quick Revision Cards, Ask-the-Hosts Q&amp;A, and PodBot coaching.</div></div>'
        '<div class="clean-card"><div class="card-title">🎧 Bulbul v4 Pro</div><div class="card-desc">Streams 24kHz multi-speaker Indian audio with emotion tags, sound reactions, and single-line retakes.</div></div>'
        '<div class="clean-card"><div class="card-title">🎯 Sarvam Prism</div><div class="card-desc">System-1 decision model scoring chapter complexity, optimal vibe, and calibrated Feynman Mastery checks.</div></div>'
        '<div class="clean-card"><div class="card-title">⚡ Token Factory</div><div class="card-desc">Lets you switch script engines across DeepSeek V4.1 Flash, GLM-5.3 Flash, and Gemma 4 on Sarvam GPUs.</div></div>'
        '<div class="clean-card"><div class="card-title">🎙️ Saaras v4</div><div class="card-desc">Transcribes uploaded lecture clips and raw multilingual voice memos directly into study notes.</div></div>'
        '<div class="clean-card"><div class="card-title">✍️ Sarvam Dictate</div><div class="card-desc">Clean live dictation mode that strips filler words ("um"), stutters, and false starts automatically.</div></div>'
        '<div class="clean-card"><div class="card-title">📑 Document AI</div><div class="card-desc">Vision-powered PDF parser extracting clean Markdown from scanned textbook pages and handouts.</div></div>'
        '<div class="clean-card"><div class="card-title">🌐 Mayura &amp; Translate</div><div class="card-desc">Translates Quick Revision Cards into 10 Indian languages in both colloquial and formal academic modes.</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    render_floating_podbot(get_secret_key())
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
    script_engine = st.selectbox("Script Engine (105B / Token Factory)", list(SCRIPT_ENGINES.keys()))
    lang_choice = st.selectbox("Language & Hosts", list(LANG_PRESETS.keys()))
    style = st.selectbox("Podcast Vibe", ["Chill Friends Explaining", "Fast Exam Crash Course", "Curiosity & Deep Dive"])
    pace = st.slider("Speaking Speed", 0.8, 1.3, 1.0, 0.05)

    st.divider()
    st.caption("8 Sarvam Products: 105B • Bulbul • Prism • Token Factory • Saaras • Dictate • Document AI • Mayura")
    st.caption("All podcast voices are AI-generated.")

H1_VOICE, H2_VOICE, LANG_CODE, H1_NAME, H2_NAME, LANG_DESC = LANG_PRESETS[lang_choice]

# Clean Workspace Top Bar
ws_back, ws_title, ws_sp, ws_theme = st.columns([1.2, 4.8, 3.2, 1.8], vertical_alignment="center")
with ws_back:
    if st.button("← Home", key="back_home", use_container_width=True):
        st.session_state["view"] = "landing"
        st.rerun()
with ws_title:
    st.markdown(
        f'<div class="brand-row">{BRAND_SVG}<span class="brand-name">PodNote Studio</span><span class="brand-badge">{H1_NAME} &amp; {H2_NAME}</span></div>',
        unsafe_allow_html=True,
    )
with ws_theme:
    mode_lbl = "☀️ Paper Light" if IS_DARK else "🌙 Studio Dark"
    st.button(mode_lbl, key="nav_theme_studio", on_click=toggle_theme, use_container_width=True)

st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

# 4 Modern Gradient Pill Workspace Tabs
ws_tab1, ws_tab2, ws_tab3, ws_tab4 = st.tabs([
    "🎙️ Podcast Studio",
    "💬 Ask the Hosts",
    "🧠 Revision & Prism",
    "📊 Diagnostics",
])

# ------------------------------------------------------------------------------
# TAB 1: PODCAST STUDIO
# ------------------------------------------------------------------------------
with ws_tab1:
    left_col, right_col = st.columns([1, 1.15], gap="large")

    with left_col:
        with st.container(border=True):
            st.markdown("#### 1. Source Material")
            st.caption("Pick a quick sample or import notes, scanned PDFs, or voice memos:")
            sc1, sc2, sc3 = st.columns(3)
            if sc1.button("📖 Book", use_container_width=True):
                st.session_state["sample_text"] = SAMPLES["📖 Book Chapter"]
            if sc2.button("⚡ Tech", use_container_width=True):
                st.session_state["sample_text"] = SAMPLES["⚡ Engineering"]
            if sc3.button("📜 History", use_container_width=True):
                st.session_state["sample_text"] = SAMPLES["📜 History / UPSC"]

            in_t1, in_t2, in_t3 = st.tabs(["📝 Notes", "📑 PDF / Doc AI", "🎙️ Voice / Dictate"])
            raw_notes = ""

            with in_t1:
                pasted = st.text_area(
                    "Study notes or book excerpt",
                    value=st.session_state.get("sample_text", ""),
                    height=195,
                    placeholder="Paste chapter notes or click a sample button above...",
                    label_visibility="collapsed",
                )
                if pasted.strip():
                    raw_notes = pasted.strip()

            with in_t2:
                use_doc_ai = st.toggle("📑 Parse with Sarvam Document AI (Vision OCR)", value=True)
                pdf = st.file_uploader("Upload book chapter or scanned PDF", type=["pdf"])
                if pdf:
                    if st.button("📄 Extract PDF Text", use_container_width=True):
                        extracted = ""
                        if use_doc_ai and api_key:
                            with st.spinner("Running Sarvam Document AI Parse job..."):
                                try:
                                    extracted = call_sarvam_doc_ai(api_key, pdf.name, pdf.getvalue(), LANG_CODE)
                                    if extracted:
                                        st.session_state["sample_text"] = extracted[:4000]
                                        st.success("Parsed cleanly with Sarvam Document AI! Loaded into Notes.")
                                        st.rerun()
                                except Exception as e:
                                    st.caption(f"Document AI fallback ({e}) — extracted locally with PyPDF.")
                        if not extracted:
                            reader = PdfReader(pdf)
                            extracted = "\n".join(p.extract_text() or "" for p in reader.pages[:5]).strip()
                            st.session_state["sample_text"] = extracted[:4000]
                            st.success(f"Loaded {len(reader.pages)} page(s) into Notes.")
                            st.rerun()

            with in_t3:
                voice_engine = st.selectbox(
                    "Voice Engine",
                    ["✍️ Sarvam Dictate (Clean filler-free notes)", "🎙️ Saaras v4 (Raw verbatim transcript)"],
                )
                mic_audio = st.audio_input("🎤 Record voice note live") if hasattr(st, "audio_input") else None
                audio_clip = st.file_uploader("Or upload WAV / MP3 / M4A (<30s)", type=["wav", "mp3", "m4a", "ogg"])
                active_audio = mic_audio or audio_clip
                if active_audio and st.button("🗣️ Convert Voice to Notes", use_container_width=True):
                    if not api_key:
                        st.error("Add your Sarvam API Key in the left sidebar first.")
                    else:
                        fname = getattr(active_audio, "name", "mic_note.wav")
                        ftype = getattr(active_audio, "type", None) or "audio/wav"
                        fbytes = active_audio.getvalue()
                        with st.spinner("Processing voice note..."):
                            try:
                                text_out = ""
                                if "Dictate" in voice_engine:
                                    try:
                                        text_out = call_sarvam_dictate(api_key, fname, fbytes, ftype)
                                    except Exception:
                                        text_out = ""
                                if not text_out:
                                    client = SarvamAI(api_subscription_key=api_key, timeout=90)
                                    stt_resp = client.speech_to_text.transcribe(
                                        file=(fname, fbytes, ftype),
                                        model="saaras:v4",
                                        mode="transcribe",
                                    )
                                    text_out = stt_resp.transcript
                                st.session_state["sample_text"] = text_out
                                st.success("Voice converted and loaded into Notes!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Voice error: {e}")

            st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)
            act1, act2 = st.columns([1.8, 1])
            if act1.button("✨ Step 1: Generate Script & Revision", type="primary", use_container_width=True):
                if not api_key:
                    st.error("Add your Sarvam API Key in the left sidebar first.")
                elif not raw_notes:
                    st.warning("Click a sample button, paste notes, extract a PDF, or record a voice note.")
                else:
                    with st.spinner("Writing 2-host script & revision takeaways..."):
                        try:
                            script_txt, rev_txt, used_eng = generate_script_and_revision(
                                api_key, raw_notes, LANG_DESC, style, script_engine
                            )
                            st.session_state["source_notes"] = raw_notes
                            st.session_state["script"] = script_txt
                            st.session_state["revision"] = rev_txt
                            st.session_state["used_engine"] = used_eng
                            st.session_state["qa_history"] = []
                            st.session_state.pop("translated_revision", None)
                            st.session_state.pop("turn_audios", None)
                            st.session_state.pop("metrics", None)
                            st.session_state.pop("prism_mastery", None)
                            st.rerun()
                        except Exception as e:
                            st.error(f"Script error: {e}")

            if act2.button("🎯 Prism Analyze", use_container_width=True):
                if not api_key:
                    st.error("Add your Sarvam API Key in the sidebar.")
                elif not raw_notes:
                    st.warning("Add study notes first.")
                else:
                    with st.spinner("Scoring notes with Sarvam Prism..."):
                        try:
                            prism_ans = call_sarvam_prism(
                                api_key,
                                raw_notes,
                                {
                                    "recommended_vibe": {
                                        "type": "choice",
                                        "instructions": "Which podcast learning style best fits these study notes?",
                                        "criteria": {
                                            "Chill Friends Explaining": "Conversational book summary, habits, philosophy, or everyday storytelling",
                                            "Fast Exam Crash Course": "Dense facts, dates, definitions, formulas, or exam revision material",
                                            "Curiosity & Deep Dive": "Technical systems, engineering processes, or conceptual deep dives",
                                        },
                                    },
                                    "complexity": {
                                        "type": "score",
                                        "instructions": "Rate the conceptual difficulty of these study notes.",
                                        "criteria": ["Beginner", "Foundational", "Intermediate", "Advanced", "Expert"],
                                    },
                                    "exam_dense": {
                                        "type": "noul",
                                        "instructions": "Are these notes dense with factual terms that benefit from quiz flashcards?",
                                    },
                                },
                            )
                            st.session_state["prism_analysis"] = prism_ans
                        except Exception as e:
                            st.error(f"Sarvam Prism error: {e}")

            if st.session_state.get("prism_analysis"):
                pa = st.session_state["prism_analysis"]
                vibe_ans = pa.get("recommended_vibe", {})
                comp_ans = pa.get("complexity", {})
                exam_ans = pa.get("exam_dense", {})
                vibe_pick = vibe_ans.get("choice", "Chill Friends Explaining")
                vibe_prob = round((vibe_ans.get("probabilities", {}).get(vibe_pick, 0) * 100))
                score_val = comp_ans.get("score", 2.0)
                score_lbl = (comp_ans.get("legend", {}) or {}).get(str(round(score_val)), "Intermediate")
                exam_prob = round(exam_ans.get("noul", 0.5) * 100)
                st.markdown(
                    f'<div class="prism-box"><b>🎯 Sarvam Prism Study Analysis</b><br>'
                    f'Recommended Vibe: <b>{vibe_pick}</b> ({vibe_prob}% prob) • '
                    f'Difficulty: <b>{score_lbl}</b> ({score_val:.1f}/4) • '
                    f'Flashcard Density: <b>{exam_prob}%</b></div>',
                    unsafe_allow_html=True,
                )

    with right_col:
        with st.container(border=True):
            st.markdown("#### 2. Studio Script & Audio Desk")
            if "script" in st.session_state:
                if st.session_state.get("used_engine"):
                    st.caption(f"Generated with **{st.session_state['used_engine']}** — edit lines or emotion tags below:")
                edited_script = st.text_area(
                    "Studio Script",
                    value=st.session_state["script"],
                    height=195,
                    label_visibility="collapsed",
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
                    '<div class="empty-box"><div style="font-size:2rem;">🎧</div>'
                    '<h4>Your Studio Desk Is Ready</h4>'
                    '<p>Select a sample topic, parse a PDF with Document AI, or dictate a voice note on the left, then click <b>Generate Script &amp; Revision</b>.</p></div>',
                    unsafe_allow_html=True,
                )

# ------------------------------------------------------------------------------
# TAB 2: ASK THE HOSTS (LIVE VOICE Q&A)
# ------------------------------------------------------------------------------
with ws_tab2:
    with st.container(border=True):
        st.markdown("#### 💬 Interrupt & Ask the Hosts")
        st.caption(f"Ask a follow-up question about your chapter—{H1_NAME} & {H2_NAME} will answer aloud.")

        if not st.session_state.get("source_notes"):
            st.markdown(
                '<div class="empty-box"><div style="font-size:1.9rem;">💬</div>'
                '<h4>Generate an Episode First</h4>'
                '<p>Head to the <b>Podcast Studio</b> tab and generate a script so the hosts know your source material.</p></div>',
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
                                api_key,
                                st.session_state["source_notes"],
                                user_q.strip(),
                                LANG_DESC,
                                script_engine,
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
# TAB 3: REVISION CARD, FEYNMAN MASTERY CHECK (PRISM) & 10-LANGUAGE TRANSLATOR
# ------------------------------------------------------------------------------
with ws_tab3:
    if not st.session_state.get("revision"):
        with st.container(border=True):
            st.markdown(
                '<div class="empty-box"><div style="font-size:1.9rem;">🧠</div>'
                '<h4>No Revision Card Yet</h4>'
                '<p>Generate a podcast in the <b>Podcast Studio</b> tab to unlock your takeaways, Sarvam Prism mastery grader, and 10-language translator.</p></div>',
                unsafe_allow_html=True,
            )
    else:
        rev_l, rev_r = st.columns(2, gap="large")
        with rev_l:
            with st.container(border=True):
                st.markdown("#### 🧠 Quick Revision Card (English)")
                st.markdown(st.session_state["revision"])

            st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
            with st.container(border=True):
                st.markdown("#### 🎯 Feynman Mastery Check (Sarvam Prism)")
                st.caption("Explain what you just learned in 1–2 sentences—Sarvam Prism grades your mastery with calibrated probabilities.")
                feynman_in = st.text_area(
                    "Your explanation",
                    height=95,
                    placeholder="In my own words, the core idea here is...",
                    label_visibility="collapsed",
                )
                if st.button("🎯 Grade My Mastery (Prism)", type="primary", use_container_width=True):
                    if not api_key:
                        st.error("Add your Sarvam API Key in the sidebar.")
                    elif not feynman_in.strip():
                        st.warning("Write a short explanation first.")
                    else:
                        with st.spinner("Evaluating with Sarvam Prism..."):
                            try:
                                state_payload = (
                                    f"SOURCE MATERIAL:\n{st.session_state.get('source_notes', '')[:2500]}\n\n"
                                    f"STUDENT EXPLANATION:\n{feynman_in.strip()}"
                                )
                                m_ans = call_sarvam_prism(
                                    api_key,
                                    state_payload,
                                    {
                                        "accurate": {
                                            "type": "noul",
                                            "instructions": "Is the student's explanation factually accurate according to the source material?",
                                        },
                                        "mastery_level": {
                                            "type": "score",
                                            "instructions": "Rate the student's conceptual mastery of the source material.",
                                            "criteria": ["Off-topic", "Surface Recall", "Partial Grasp", "Solid Understanding", "Exam-Ready Mastery"],
                                        },
                                    },
                                )
                                st.session_state["prism_mastery"] = m_ans
                            except Exception as e:
                                st.error(f"Sarvam Prism error: {e}")

                if st.session_state.get("prism_mastery"):
                    pm = st.session_state["prism_mastery"]
                    acc_p = round(pm.get("accurate", {}).get("noul", 0) * 100)
                    sc = pm.get("mastery_level", {}).get("score", 0.0)
                    lvl = (pm.get("mastery_level", {}).get("legend", {}) or {}).get(str(round(sc)), "Graded")
                    st.markdown(
                        f'<div class="prism-box"><b>Result: {lvl}</b> ({sc:.1f}/4.0)<br>'
                        f'Factual Accuracy Probability: <b>{acc_p}%</b> (via <code>sarvam-prism</code>)</div>',
                        unsafe_allow_html=True,
                    )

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
        st.markdown("#### 📊 Beta Tester Telemetry & 8-Product Sarvam Stack")
        m = st.session_state.get("metrics")
        if m:
            d1, d2, d3, d4 = st.columns(4)
            d1.metric("Total Synthesis Time", f"{m['total_time']}s")
            d2.metric("Avg Latency / Turn", f"{m['avg_latency']}s")
            d3.metric("Turns Streamed", m["turns"])
            d4.metric("Total Characters", m["chars"])
            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
            st.write("**Emotion & Sound Tags Triggered:**", ", ".join(m["tags"]))
            st.write("**Active Script Engine:**", st.session_state.get("used_engine", script_engine))
            st.write("**Audio Config:** `bulbul:v4-pro` • `24000 Hz` MP3 streaming • Auto-chunked under 420 chars")
        else:
            st.info("Record a podcast in the **Podcast Studio** tab to populate live latency and tag diagnostics.")

        st.divider()
        st.markdown(
            '<div class="card-grid-4">'
            '<div class="clean-card"><div class="card-title">🧠 Sarvam 105B</div><div class="card-desc">Podcast scripts, revision quiz, live Q&amp;A, and PodBot study companion.</div></div>'
            '<div class="clean-card"><div class="card-title">🎧 Bulbul v4 Pro</div><div class="card-desc">24kHz multi-speaker audio, emotion cues, retakes, and spoken PodBot replies.</div></div>'
            '<div class="clean-card"><div class="card-title">🎯 Sarvam Prism</div><div class="card-desc">Calibrated study difficulty analyzer and Feynman mastery grader.</div></div>'
            '<div class="clean-card"><div class="card-title">⚡ Token Factory</div><div class="card-desc">Multi-model switcher (DeepSeek V4.1 Flash, GLM-5.3 Flash, Gemma 4).</div></div>'
            '<div class="clean-card"><div class="card-title">🎙️ Saaras v4</div><div class="card-desc">Raw multilingual voice note &amp; lecture clip transcription.</div></div>'
            '<div class="clean-card"><div class="card-title">✍️ Sarvam Dictate</div><div class="card-desc">Clean dictation stripping filler words and false starts.</div></div>'
            '<div class="clean-card"><div class="card-title">📑 Document AI</div><div class="card-desc">Async Vision OCR PDF parser extracting clean Markdown.</div></div>'
            '<div class="clean-card"><div class="card-title">🌐 Mayura &amp; Translate</div><div class="card-desc">Colloquial and academic translation across 10 Indian languages.</div></div>'
            '</div>',
            unsafe_allow_html=True,
        )

render_floating_podbot(api_key, H1_VOICE, LANG_CODE)
