# VoiceMorph Studio (100% Free & Unlimited — No Google API)

A full-stack **Video & Audio Voice Changer, Exact Voice Cloner, FFmpeg Voice Effects, Video Upscaler (720p/1080p/4K), and Local Character Swap** tool powered by free, unlimited, no-API-key engines:

- **Voice Presets & TTS**: `edge-tts` (Microsoft Edge Neural TTS — Tamil, English, Indian English & character voices)
- **Speech Transcription**: Local `openai/whisper-small` (offline, 99 languages including Tamil)
- **Exact Voice Cloning**: Local `Seed-VC` (`backend/local_voice_cloner.py`)
- **Voice Effects (Fast)**: Local FFmpeg (`rubberband` pitch/tempo, Tremolo, Chipmunk, Deep Bass, Robot, Echo, Radio)
- **Video Upscale**: Local FFmpeg (`720p HD`, `1080p FHD`, `4K UHD` with Lanczos + sharpening)
- **Character Detection & Swap**: Local `hustvl/yolos-tiny` + `OpenCV` tracking & alpha compositing

---

## Run Anywhere Directly from GitHub

### Option 1: GitHub Codespaces (1-Click, Free — Works on Any Device)
1. Open https://github.com/plestarperumal/voicemorph-studio
2. Click the green **`<> Code`** button → **`Codespaces`** → **`Create codespace on master`**.
3. Wait for setup to finish (installs Python, FFmpeg, Node, and starts both servers automatically via `.devcontainer/devcontainer.json`).
4. Click the forwarded **port `5173`** link to open the live web app from anywhere!

### Option 2: GitHub Pages (Frontend UI Only)
- Live UI: https://plestarperumal.github.io/voicemorph-studio/
- Note: GitHub Pages only hosts static HTML/JS/CSS, so open **Settings** in the UI and enter a running backend URL (such as your Codespaces port `8000` URL, Render/Hugging Face Spaces URL, or `http://127.0.0.1:8000`).

### Option 3: Cloud Docker Hosting (Permanent 24/7 Public URL)
- **Hugging Face Spaces** (Free 16 GB RAM CPU — best for Seed-VC & Whisper): Create a new **Docker** Space using this repo's `Dockerfile` and set port to `8000`.
- **Render**: Connect this repo on https://dashboard.render.com/ (uses `render.yaml` + `Dockerfile`).

### Option 4: Run Locally
```powershell
git clone https://github.com/plestarperumal/voicemorph-studio.git
cd voicemorph-studio

# Backend
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000

# Frontend (new terminal)
cd frontend
npm ci
npm run dev
```
