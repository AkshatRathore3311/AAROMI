# AROMA (AAROMI) — Personalized AI Voice Assistant

AROMA is a full-stack AI voice assistant that records speech in the browser, transcribes it locally with Whisper, generates a response using Google Gemini, and synthesizes a voice-cloned audio reply using XTTS-v2.

---

## Architecture Overview

```
┌─────────────────────────┐       POST /api/v1/voice/ask        ┌──────────────────────────────────┐
│   Frontend (React/Vite) │ ─────── (FormData: audio) ────────▶ │       Backend (FastAPI)          │
│   http://localhost:5173 │                                     │       http://127.0.0.1:8000      │
│                         │ ◀── { transcript, reply, audio_url }│                                  │
└─────────────────────────┘                                     └──────────────────────────────────┘
                                                                                  │
                                                      ┌───────────────────────────┼───────────────────────────┐
                                                      ▼                           ▼                           ▼
                                            1. Speech-to-Text             2. LLM Generation           3. Text-to-Speech
                                            (faster-whisper)               (Google Gemini)               (Coqui XTTS-v2)
                                         cpu / int8, multilingual        via google-genai SDK      clones BACKEND/test_audio.wav
```

---

## Project Structure

```text
AAROMI/
├── README.md
├── package.json                        # Root Tailwind CSS dependencies
├── BACKEND/
│   ├── .env                            # Environment variables (GEMINI_API_KEY, GEMINI_MODEL)
│   ├── req.txt                         # Python requirements (partial; see Setup below)
│   ├── test_audio.wav                  # Reference speaker voice sample for XTTS-v2 cloning
│   ├── test_speech.py                  # CLI test script for Whisper transcription
│   ├── test_tts.py                     # CLI test script for XTTS-v2 voice cloning
│   ├── generated_audio/                # Temporary output directory for synthesized .wav files
│   └── app/
│       ├── main.py                     # FastAPI app initialization, CORS, router registration
│       ├── routes/
│       │   ├── chat.py                 # POST /api/v1/chat (text-only chat endpoint)
│       │   └── voice.py                # POST /api/v1/voice/ask & GET /api/v1/voice/audio/{filename}
│       └── services/
│           ├── speech_service.py       # SpeechRecognitionService (faster-whisper "small")
│           ├── llm_service.py          # Gemini async client (google-genai)
│           └── tts_service.py          # TextToSpeechService (Coqui XTTS-v2, lazy-loaded)
└── FRONTEND/
    ├── index.html
    ├── package.json                    # React 19, Vite 8, Tailwind CSS v4, lucide-react
    ├── vite.config.js
    └── src/
        ├── main.jsx                    # React entry point
        ├── App.jsx                     # Main voice assistant UI & MediaRecorder logic
        ├── App.css / index.css         # Styling
        └── component/
            └── chatwindow.jsx          # Placeholder (currently empty)
```

---

## How Each Part Works

### 1. Backend (`BACKEND/`)

* **Entry Point (`BACKEND/app/main.py`)**:
  * Initializes the `FastAPI` app (`title="AROMA"`, `version="1.0.0"`).
  * Enables CORS for `http://localhost:5173` and `http://127.0.0.1:5173`.
  * Mounts `chat_router` and `voice_router` under `/api/v1`.
  * Provides `GET /` (status check) and `GET /health` (health check).

* **Services (`BACKEND/app/services/`)**:
  * **`speech_service.py`**: Loads `faster_whisper.WhisperModel("small", device="cpu", compute_type="int8")` at startup. `transcribe_audio(audio_path)` transcribes audio with `beam_size=5` and `language=None` (auto-detects multilingual speech).
  * **`llm_service.py`**: Loads `GEMINI_API_KEY` and `GEMINI_MODEL` from `.env` via `python-dotenv` and calls `client.aio.models.generate_content` asynchronously using the `google-genai` SDK.
  * **`tts_service.py`**: Wraps Coqui TTS (`tts_models/multilingual/multi-dataset/xtts_v2`). Uses CUDA if available, otherwise CPU. The model is lazy-loaded on the first `generate_speech(...)` call and clones the voice from a reference WAV file.

* **API Endpoints**:
  * `POST /api/v1/chat`:
    * **Body**: `{ "message": "..." }`
    * **Response**: `{ "reply": "..." }`
    * Text-only endpoint that sends the prompt directly to Gemini.
  * `POST /api/v1/voice/ask`:
    * **Body**: `multipart/form-data` with field `audio` (`.wav`, `.mp3`, `.m4a`, or `.webm`, max 25 MB).
    * **Pipeline**:
      1. Saves the uploaded audio to a temporary file.
      2. Transcribes speech via `speech_service.transcribe_audio`.
      3. Generates a reply via `llm_service.generate_response`.
      4. Synthesizes spoken audio via `tts_service.generate_speech` using `BACKEND/test_audio.wav` as the speaker reference, saving `<uuid>.wav` in `BACKEND/generated_audio/`.
      5. Deletes the temporary uploaded file and returns `{ "transcript": "...", "reply": "...", "audio_url": "/api/v1/voice/audio/<uuid>.wav" }`.
  * `GET /api/v1/voice/audio/{filename}`:
    * Serves the generated `.wav` file from `BACKEND/generated_audio/` and removes it from disk after sending via a `BackgroundTask`.

### 2. Frontend (`FRONTEND/`)

* **`FRONTEND/src/App.jsx`**:
  * Requests microphone access via `navigator.mediaDevices.getUserMedia({ audio: true })` and records using `MediaRecorder`.
  * On stop, packages the recorded `Blob` into `FormData` (inferring `.webm`, `.m4a`, or `.wav` from MIME type) and sends it to `http://127.0.0.1:8000/api/v1/voice/ask`.
  * Renders the animated voice orb, recording controls, error messages, recognized speech (`YOU SAID`), and Gemini response (`AROMA'S RESPONSE`).
  * *Note*: `audio_url` is returned by the backend, though `App.jsx` currently displays the text transcript and reply without playing the audio file yet.

---

## Setup & Running Locally

### Prerequisites

* **Python 3.10+** (a `venv/` directory is present at the repo root)
* **Node.js & npm**
* **Google Gemini API Key**

### 1. Backend Setup

1. Create/activate a Python virtual environment (or use the existing `venv/` at the project root):
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```
2. Install Python dependencies (note: `BACKEND/req.txt` lists `fastapi`, `uvicorn`, `google-genai`, and `python-dotenv`—written with a typo `python-dotenvne`; the voice pipeline also requires `faster-whisper`, `TTS`, and `torch`):
   ```powershell
   pip install fastapi uvicorn google-genai python-dotenv faster-whisper TTS torch python-multipart
   ```
3. Configure `BACKEND/.env`:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   GEMINI_MODEL=gemini-2.5-flash
   ```
4. Ensure a reference voice file exists at `BACKEND/test_audio.wav` (used by XTTS-v2 for voice cloning).
5. Start the FastAPI server from `BACKEND/`:
   ```powershell
   cd BACKEND
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

### 2. Frontend Setup

1. Install dependencies and start the Vite dev server from `FRONTEND/`:
   ```powershell
   cd FRONTEND
   npm install
   npm run dev
   ```
2. Open `http://localhost:5173` in your browser and allow microphone access.

---

## Standalone Test Scripts (`BACKEND/`)

* **Test Speech-to-Text**:
  ```powershell
  cd BACKEND
  python test_speech.py
  ```
  Prompts for a local audio file path and prints the Whisper transcription.

* **Test Text-to-Speech (Voice Cloning)**:
  ```powershell
  cd BACKEND
  python test_tts.py
  ```
  Prompts for a reference `.wav` path, text to speak, and language (`en` or `hi`), then saves the output to `BACKEND/generated_audio/test_output.wav`.
