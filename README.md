---
title: VoiceMorph Studio
emoji: 🎙️
colorFrom: indigo
colorTo: purple
sdk: docker
app_port: 7860
pinned: false
---

# VoiceMorph Studio (100% Free & Unlimited — No Google API)

A full-stack **Video & Audio Voice Changer, Exact Voice Cloner, FFmpeg Voice Effects, Video Upscaler (720p/1080p/4K), and Local Character Swap** tool powered by free, unlimited, no-API-key engines:

- **Voice Presets & TTS**: `edge-tts` (Microsoft Edge Neural TTS — all 8 official Tamil neural voices + 10 expressive Tamil tones + English & character voices)
- **Speech Transcription**: Local `openai/whisper-small` (offline, 99 languages including Tamil)
- **Exact Voice Cloning**: Local `Seed-VC` (`backend/local_voice_cloner.py`)
- **Voice Effects (Fast)**: Local FFmpeg (`rubberband` pitch/tempo, Tremolo, Chipmunk, Deep Bass, Robot, Echo, Radio)
- **Video Upscale**: Local FFmpeg (`720p HD`, `1080p FHD`, `4K UHD` with Lanczos + sharpening)
- **Character Detection & Swap**: Local `hustvl/yolos-tiny` + `OpenCV` tracking & alpha compositing

---

## Run Anywhere (Permanent 24/7 Universal URL — Works on Phone, PC & Any Network)

### Option 1: Hugging Face Spaces (Free 16 GB RAM CPU — Best!)
1. Go to https://huggingface.co/new-space
2. Name it **`voicemorph-studio`**, select **Docker** (Blank), **Public**, and click **Create Space**.
3. Upload or push this repo (`https://github.com/plestarperumal/voicemorph-studio`) to the Space.
4. Once built, Hugging Face gives you a **permanent 24/7 HTTPS URL**:
   `https://<your-hf-username>-voicemorph-studio.hf.space`
   — works on **any phone, any laptop, any Wi-Fi or 4G/5G network**, with **zero `Failed to fetch` errors**!

### Option 2: GitHub Codespaces (1-Click Free Cloud)
1. Open https://github.com/plestarperumal/voicemorph-studio
2. Click **`<> Code`** → **`Codespaces`** → **`Create codespace on master`**.
3. Click the forwarded **port `5173`** link in the **Ports** tab.

### Option 3: Render (Docker)
- Connect `plestarperumal/voicemorph-studio` on https://dashboard.render.com/ (uses `render.yaml` + `Dockerfile`).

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
