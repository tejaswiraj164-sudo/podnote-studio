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
| **Sarvam 105B** | Generates structured 2-host podcast scripts and Quick Revision Cards from source notes. |
| **Bulbul (TTS)** | Streams 24kHz expressive, multi-speaker Indian language audio with emotion and sound tags. |
| **Saaras (STT)** | Transcribes uploaded voice notes and lecture audio clips into text notes. |
| **Mayura (Translate)** | Translates Quick Revision Cards into 10 Indian languages in `modern-colloquial` mode. |

---

## 🚀 Run Locally

1. **Clone the repository**
   ```bash
   git clone [https://github.com/tejaswiraj164-sudo/podnote-studio.git](https://github.com/tejaswiraj164-sudo/podnote-studio.git)
   cd podnote-studio
