# 🎙️ PodNote Studio

**NotebookLM for India** — Turn dense lecture PDFs, study notes, and voice memos into natural, expressive 2-host podcasts and multilingual revision cards.

🔗 **Live Demo:** [podnote-studio.streamlit.app](https://podnote-studio.streamlit.app/)

---

## ✨ Key Features

* **3 Input Modes:** Paste raw notes, upload a lecture PDF, or transcribe a voice note/lecture clip directly into study material.
* **Expressive 2-Host Banter:** Generates punchy, conversational scripts with emotion tags (`<happy>`, `<confused>`, `<whisper>`) and natural reactions (`[LAUGH]`, `[SIGH]`).
* **3 Indian Language Presets:**
  * **English Banter** (Shubh & Aparna)
  * **Hinglish Podcast** (Shubh & Ishita)
  * **Hindi Studio** (Mohit & Ritu)
* **Per-Line Studio Retakes:** Edit any line or emotion tag in the script and re-record just that single turn without regenerating the whole episode.
* **Multilingual Quick Revision Card:** Automatically generates key takeaways and rapid-fire quiz questions, with 1-click translation into **10 Indian languages (Hindi, Odia, Bengali, Tamil, Telugu, Marathi, Kannada, Malayalam, Gujarati, and Punjabi)**.
* **Studio Diagnostics & Export:** Tracks per-turn latency, character counts, and triggered emotion tags, with 1-click **24kHz MP3** download.

---
## 🛠️ Sarvam AI Stack

| Product | Role in PodNote Studio |
| :--- | :--- |
| **Sarvam 105B** | Generates structured 2-host podcast scripts, Quick Revision Cards, Ask-the-Hosts voice Q&A, and PodBot study coaching. |
| **Bulbul (TTS)** | Streams 24kHz expressive, multi-speaker Indian language audio (`bulbul:v4-pro`) with emotion tags, per-line retakes, and spoken PodBot replies. |
| **Sarvam Prism** | Scores study note complexity, recommends optimal podcast vibes, and grades Feynman Mastery checks with calibrated probabilities (`sarvam-prism`). |
| **Token Factory** | Powers the sidebar script-engine switcher across open-weight models (`deepseekv4.1-flash-1214`, `glm5.3-flash`, `gemma4`) via `/v2/chat/completions`. |
| **Saaras (STT)** | Transcribes uploaded voice memos and live browser microphone clips into raw text notes (`saaras:v4`). |
| **Dictate** | Converts live voice notes into clean, filler-free study text in `codemix` mode (`/v2/dictate`). |
| **Document AI** | Runs Vision OCR PDF parsing jobs (`/doc-ai/v1/job/parse`) to extract clean Markdown from scanned chapters and handouts. |
| **Mayura / Sarvam Translate** | Translates Quick Revision Cards into 10 Indian languages in `modern-colloquial` (`mayura:v1`) and `formal` (`sarvam-translate:v1`) modes. |
---

## 🚀 Run Locally

1. **Clone the repository**
   ```bash
   git clone [https://github.com/tejaswiraj164-sudo/podnote-studio.git](https://github.com/tejaswiraj164-sudo/podnote-studio.git)
   cd podnote-studio
