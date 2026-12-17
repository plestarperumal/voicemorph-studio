# VoiceMorph Studio

An AI-powered **Video & Audio Voice Changer and Voice Cloner** built with **React + Vite + Tailwind CSS** and **Python FastAPI + FFmpeg + Gemini API**.

## Features
- **Upload Video or Audio**: Supports MP4, MOV, WebM, MKV, MP3, WAV, M4A, OGG, FLAC.
- **Automatic Speech Transcription**: Uses `gemini-3.5-transcribe` to extract and transcribe speech (with editable transcript).
- **Built-in Voice Presets**: Choose from 12 curated Male, Female, and Character presets powered by Gemini 3.8 TTS (`gemini-3.8-flash-tts` / `gemini-3.8-flash-lite-tts`).
- **Clone Your Own Uploaded Audio Voice**: Uses Gemini Voice Replication (`POST /v1beta/voices`, `type="replicated"`) with an uploaded reference voice sample (10–30s) and an in-browser microphone recorder (or file upload) for the required speaker consent recording.
- **Design Custom AI Voices**: Describe any voice persona in natural language (`type="prompted"`).
- **Video Audio Replacement**: Automatically merges the newly synthesized voice back into the uploaded video using FFmpeg.

## Prerequisites
- Python 3.12+
- Node.js 20+
- FFmpeg (`ffmpeg` and `ffprobe` on PATH)
- A Gemini API Key (`GEMINI_API_KEY`) — Voice Replication requires a Paid Tier (Tier 1+) Gemini API project.

## Running Locally

### 1. Backend (FastAPI)
```powershell
cd backend
copy .env.example .env
# Add your GEMINI_API_KEY to backend/.env (or enter it in the web UI Settings)
.\.venv\Scripts\uvicorn.exe main:app --reload --port 8000
```

### 2. Frontend (React + Vite)
```powershell
cd frontend
npm run dev
```

Open `http://localhost:5173` in your browser.
