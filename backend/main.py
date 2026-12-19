import os
import shutil
import uuid
from pathlib import Path
from typing import List, Optional

from PIL import Image
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from gemini_service import (
    CONSENT_STATEMENT,
    PRESET_VOICES,
    clone_voice_free,
    create_designed_voice,
    create_replicated_voice,
    detect_characters_in_frame,
    edit_video_character_swap,
    get_client,
    list_custom_voices,
    synthesize_speech,
    transcribe_audio,
)
from local_voice_cloner import (
    convert_audio_with_local_voice,
    create_local_cloned_voice,
    delete_local_voice,
    get_local_voice_meta,
    list_local_voices,
)
from media_utils import (
    apply_voice_effect,
    extract_audio_wav,
    extract_video_frame,
    merge_audio_with_video,
    optimize_image_for_omni,
    prepare_video_for_omni,
    probe_media,
    upscale_video_only,
)

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
STORAGE_DIR = BASE_DIR / "storage" / "jobs"
PREVIEW_DIR = BASE_DIR / "storage" / "previews"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="VoiceMorph Studio API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class DesignVoiceRequest(BaseModel):
    display_name: str
    prompt: str
    gender: Optional[str] = None
    language_code: str = "en-US"


class ConvertRequest(BaseModel):
    job_id: str
    transcript: str
    voice_id: str
    style: Optional[str] = None
    tts_model: str = "gemini-3.8-flash-tts"
    direct_transfer: bool = False
    fx_pitch: float = 0.0
    fx_tempo: float = 1.0
    fx_preset: str = "none"
    video_resolution: str = "original"


class UpscaleRequest(BaseModel):
    job_id: str
    video_resolution: str = "1080p"


class CustomPreviewRequest(BaseModel):
    text: str
    style: Optional[str] = None
    tts_model: str = "gemini-3.8-flash-tts"


def _resolve_preset(voice_id: str) -> tuple[str, Optional[str]]:
    """Map a preset ID to (actual_gemini_voice, default_style)."""
    for preset in PRESET_VOICES:
        if preset["id"] == voice_id:
            return preset["voice"], preset["default_style"]
    return voice_id, None


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "has_env_key": bool(os.getenv("GEMINI_API_KEY", "").strip()),
    }


@app.get("/api/voices/presets")
def get_presets():
    return {
        "presets": PRESET_VOICES,
        "consent_statement": CONSENT_STATEMENT,
    }


@app.get("/api/voices/custom")
def get_custom_voices(x_gemini_api_key: Optional[str] = Header(default=None)):
    voices = list_local_voices()
    try:
        client = get_client(x_gemini_api_key)
        voices.extend(list_custom_voices(client))
    except Exception:
        pass
    return {"voices": voices}


@app.post("/api/voices/design")
def design_voice(
    req: DesignVoiceRequest,
    x_gemini_api_key: Optional[str] = Header(default=None),
):
    try:
        client = get_client(x_gemini_api_key)
        result = create_designed_voice(
            client=client,
            display_name=req.display_name,
            prompt=req.prompt,
            gender=req.gender,
            language_code=req.language_code,
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Voice design failed: {exc}")


@app.post("/api/voices/replicate")
async def replicate_voice(
    display_name: str = Form(...),
    source_audio: UploadFile = File(...),
    consent_audio: Optional[UploadFile] = File(default=None),
    mode: str = Form("local"),
    x_gemini_api_key: Optional[str] = Header(default=None),
):
    temp_dir = STORAGE_DIR / f"rep_{uuid.uuid4().hex[:10]}"
    temp_dir.mkdir(parents=True, exist_ok=True)
    try:
        src_ext = Path(source_audio.filename or "source.wav").suffix or ".wav"
        raw_source = temp_dir / f"raw_source{src_ext}"
        wav_source = temp_dir / "source_24k.wav"

        with raw_source.open("wb") as f:
            shutil.copyfileobj(source_audio.file, f)

        extract_audio_wav(raw_source, wav_source, sample_rate=24000, max_duration=60)

        if mode == "local":
            return create_local_cloned_voice(
                display_name=display_name.strip() or "My Exact Cloned Voice",
                source_wav_path=wav_source,
            )

        client = get_client(x_gemini_api_key)

        if mode == "paid":
            if consent_audio is None:
                raise HTTPException(
                    status_code=400,
                    detail="Consent audio is required for Paid Tier biometric voice replication.",
                )
            con_ext = Path(consent_audio.filename or "consent.webm").suffix or ".webm"
            raw_consent = temp_dir / f"raw_consent{con_ext}"
            wav_consent = temp_dir / "consent_24k.wav"
            with raw_consent.open("wb") as f:
                shutil.copyfileobj(consent_audio.file, f)
            extract_audio_wav(raw_consent, wav_consent, sample_rate=24000, max_duration=30)

            return create_replicated_voice(
                client=client,
                display_name=display_name.strip() or "My Cloned Voice",
                source_wav_path=wav_source,
                consent_wav_path=wav_consent,
            )

        return clone_voice_free(
            client=client,
            display_name=display_name.strip() or "My Cloned Voice",
            source_wav_path=wav_source,
        )
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Voice cloning failed: {exc}")
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


@app.delete("/api/voices/{voice_id}")
def delete_custom_voice(
    voice_id: str,
    x_gemini_api_key: Optional[str] = Header(default=None),
):
    if voice_id.startswith("local_"):
        deleted = delete_local_voice(voice_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Local voice not found.")
        return {"deleted": True, "id": voice_id}
    try:
        client = get_client(x_gemini_api_key)
        client.voices.delete(id=voice_id)
        preview_file = PREVIEW_DIR / f"{voice_id}.wav"
        preview_file.unlink(missing_ok=True)
        return {"deleted": True, "id": voice_id}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to delete voice: {exc}")


@app.get("/api/voices/{voice_id}/preview")
def preview_voice(
    voice_id: str,
    x_gemini_api_key: Optional[str] = Header(default=None),
):
    if voice_id.startswith("local_"):
        ref_path = (BASE_DIR / "storage" / "local_voices" / voice_id / "reference.wav").resolve()
        if not ref_path.exists():
            raise HTTPException(status_code=404, detail="Local voice reference audio not found.")
        return FileResponse(ref_path, media_type="audio/wav")

    preview_path = (PREVIEW_DIR / f"{voice_id}.wav").resolve()
    if not str(preview_path).startswith(str(PREVIEW_DIR.resolve())):
        raise HTTPException(status_code=400, detail="Invalid voice ID.")

    if preview_path.exists():
        return FileResponse(preview_path, media_type="audio/wav")

    try:
        client = get_client(x_gemini_api_key)
        gemini_voice, default_style = _resolve_preset(voice_id)
        wav_bytes = synthesize_speech(
            client=client,
            text="Hello! This is a preview of how my voice sounds in VoiceMorph Studio.",
            voice=gemini_voice,
            style=default_style,
            model="gemini-3.8-flash-lite-tts",
        )
        preview_path.write_bytes(wav_bytes)
        return FileResponse(preview_path, media_type="audio/wav")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Preview failed: {exc}")


@app.post("/api/voices/{voice_id}/preview")
def preview_voice_with_text(
    voice_id: str,
    req: CustomPreviewRequest,
    x_gemini_api_key: Optional[str] = Header(default=None),
):
    text = (req.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Please enter text to preview.")

    temp_dir = STORAGE_DIR / f"_prev_{uuid.uuid4().hex[:8]}"
    temp_dir.mkdir(parents=True, exist_ok=True)
    try:
        client = get_client(x_gemini_api_key)
        if voice_id.startswith("local_"):
            meta = get_local_voice_meta(voice_id)
            if not meta:
                raise HTTPException(status_code=404, detail="Local cloned voice not found.")
            gender_hint = (meta.get("analysis") or {}).get("gender_hint", "male")
            base_voice = "Zephyr" if gender_hint == "female" else "Charon"
            wav_bytes = synthesize_speech(
                client=client,
                text=text,
                voice=base_voice,
                style=req.style,
                model=req.tts_model,
            )
            raw_path = temp_dir / "tts_raw.wav"
            out_path = temp_dir / "tts_cloned.wav"
            raw_path.write_bytes(wav_bytes)
            convert_audio_with_local_voice(raw_path, voice_id, out_path)
            return Response(content=out_path.read_bytes(), media_type="audio/wav")

        gemini_voice, default_style = _resolve_preset(voice_id)
        effective_style = req.style.strip() if req.style and req.style.strip() else default_style
        wav_bytes = synthesize_speech(
            client=client,
            text=text,
            voice=gemini_voice,
            style=effective_style,
            model=req.tts_model,
        )
        return Response(content=wav_bytes, media_type="audio/wav")
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Custom text preview failed: {exc}")
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


@app.post("/api/transcribe")
async def upload_and_transcribe(
    file: UploadFile = File(...),
    x_gemini_api_key: Optional[str] = Header(default=None),
):
    job_id = uuid.uuid4().hex[:12]
    job_dir = STORAGE_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    ext = Path(file.filename or "media.mp4").suffix.lower() or ".mp4"
    input_filename = f"original{ext}"
    input_path = job_dir / input_filename

    try:
        with input_path.open("wb") as f:
            shutil.copyfileobj(file.file, f)

        info = probe_media(input_path)
        if not info["has_audio"] and not info["has_video"]:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file does not contain any video or audio stream.",
            )

        transcript = ""
        if info["has_audio"]:
            extracted_wav = job_dir / "extracted.wav"
            extract_audio_wav(input_path, extracted_wav, sample_rate=24000)
            try:
                client = get_client(x_gemini_api_key)
                transcript = transcribe_audio(client, extracted_wav)
            except Exception:
                transcript = ""

        return {
            "job_id": job_id,
            "has_video": info["has_video"],
            "has_audio": info["has_audio"],
            "duration": info["duration"],
            "original_filename": file.filename,
            "original_url": f"/api/files/{job_id}/{input_filename}",
            "transcript": transcript,
        }
    except HTTPException:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise
    except ValueError as exc:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Transcription failed: {exc}")


@app.post("/api/convert")
def convert_voice(
    req: ConvertRequest,
    x_gemini_api_key: Optional[str] = Header(default=None),
):
    job_dir = STORAGE_DIR / req.job_id
    if not job_dir.exists():
        raise HTTPException(status_code=404, detail="Upload job not found. Please upload again.")

    original_files = list(job_dir.glob("original.*"))
    if not original_files:
        raise HTTPException(status_code=404, detail="Original media file missing.")

    original_path = original_files[0]
    info = probe_media(original_path)

    try:
        tts_wav_path = job_dir / "synthesized.wav"

        if req.voice_id == "fx_effect":
            extracted_wav = job_dir / "extracted.wav"
            if not extracted_wav.exists():
                extract_audio_wav(original_path, extracted_wav, sample_rate=24000)
            apply_voice_effect(
                extracted_wav,
                tts_wav_path,
                pitch_semitones=req.fx_pitch,
                tempo=req.fx_tempo,
                effect=req.fx_preset,
            )
        elif req.voice_id.startswith("local_"):
            if req.direct_transfer:
                extracted_wav = job_dir / "extracted.wav"
                if not extracted_wav.exists():
                    extract_audio_wav(original_path, extracted_wav, sample_rate=24000)
                convert_audio_with_local_voice(extracted_wav, req.voice_id, tts_wav_path)
            else:
                client = get_client(x_gemini_api_key)
                effective_style = req.style.strip() if req.style and req.style.strip() else None
                meta = get_local_voice_meta(req.voice_id) or {}
                gender_hint = (meta.get("analysis") or {}).get("gender_hint", "male")
                base_voice = "Zephyr" if gender_hint == "female" else "Charon"
                wav_bytes = synthesize_speech(
                    client=client,
                    text=req.transcript,
                    voice=base_voice,
                    style=effective_style,
                    model=req.tts_model,
                )
                tts_raw_path = job_dir / "tts_raw.wav"
                tts_raw_path.write_bytes(wav_bytes)
                convert_audio_with_local_voice(tts_raw_path, req.voice_id, tts_wav_path)
        else:
            client = get_client(x_gemini_api_key)
            gemini_voice, default_style = _resolve_preset(req.voice_id)
            effective_style = req.style.strip() if req.style and req.style.strip() else default_style

            wav_bytes = synthesize_speech(
                client=client,
                text=req.transcript,
                voice=gemini_voice,
                style=effective_style,
                model=req.tts_model,
            )
            tts_wav_path.write_bytes(wav_bytes)

        if info["has_video"]:
            output_filename = f"converted_{uuid.uuid4().hex[:6]}.mp4"
            output_path = job_dir / output_filename
            merge_audio_with_video(
                original_path,
                tts_wav_path,
                output_path,
                upscale_resolution=req.video_resolution,
            )
        else:
            output_filename = f"converted_{uuid.uuid4().hex[:6]}.wav"
            output_path = job_dir / output_filename
            shutil.copy2(tts_wav_path, output_path)

        return {
            "job_id": req.job_id,
            "has_video": info["has_video"],
            "output_filename": output_filename,
            "output_url": f"/api/files/{req.job_id}/{output_filename}",
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Voice conversion failed: {exc}")


@app.post("/api/upscale")
def upscale_video_endpoint(req: UpscaleRequest):
    job_dir = STORAGE_DIR / req.job_id
    if not job_dir.exists():
        raise HTTPException(status_code=404, detail="Upload job not found. Please upload again.")

    original_files = list(job_dir.glob("original.*"))
    if not original_files:
        raise HTTPException(status_code=404, detail="Original media file missing.")

    original_path = original_files[0]
    info = probe_media(original_path)
    if not info["has_video"]:
        raise HTTPException(status_code=400, detail="Uploaded file is not a video.")

    try:
        output_filename = f"upscaled_{req.video_resolution}_{uuid.uuid4().hex[:6]}.mp4"
        output_path = job_dir / output_filename
        upscale_video_only(original_path, output_path, req.video_resolution)
        return {
            "job_id": req.job_id,
            "has_video": True,
            "output_filename": output_filename,
            "output_url": f"/api/files/{req.job_id}/{output_filename}",
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Video upscale failed: {exc}")


@app.post("/api/video/analyze-characters")
def analyze_video_characters(
    job_id: str = Form(...),
    x_gemini_api_key: Optional[str] = Header(default=None),
):
    job_dir = STORAGE_DIR / job_id
    if not job_dir.exists():
        raise HTTPException(status_code=404, detail="Upload job not found. Please upload again.")

    original_files = list(job_dir.glob("original.*"))
    if not original_files:
        raise HTTPException(status_code=404, detail="Original media file missing.")

    original_path = original_files[0]
    info = probe_media(original_path)
    if not info["has_video"]:
        raise HTTPException(status_code=400, detail="Uploaded file is not a video.")

    try:
        client = get_client(x_gemini_api_key)
        ts = min(1.5, (info["duration"] or 3.0) / 3.0)
        frame_path = job_dir / "preview_frame.jpg"
        extract_video_frame(original_path, frame_path, timestamp_sec=ts)

        detected = detect_characters_in_frame(client, frame_path)
        img = Image.open(frame_path).convert("RGB")
        w, h = img.size

        characters = []
        for idx, item in enumerate(detected):
            ymin, xmin, ymax, xmax = item["box_2d"]
            pad_x = int((xmax - xmin) * 0.05)
            pad_y = int((ymax - ymin) * 0.05)
            left = max(0, int(((xmin - pad_x) / 1000.0) * w))
            top = max(0, int(((ymin - pad_y) / 1000.0) * h))
            right = min(w, int(((xmax + pad_x) / 1000.0) * w))
            bottom = min(h, int(((ymax + pad_y) / 1000.0) * h))
            if right <= left or bottom <= top:
                continue

            crop = img.crop((left, top, right, bottom))
            char_filename = f"char_{idx}.jpg"
            crop.save(job_dir / char_filename, format="JPEG", quality=90)
            characters.append({
                "id": f"char_{idx}",
                "label": item["label"],
                "thumbnail_url": f"/api/files/{job_id}/{char_filename}",
            })

        return {
            "job_id": job_id,
            "frame_url": f"/api/files/{job_id}/preview_frame.jpg",
            "characters": characters,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Character detection failed: {exc}")


@app.post("/api/video/character-swap")
def character_swap_video(
    job_id: str = Form(...),
    prompt: str = Form(""),
    aspect_ratio: str = Form("9:16"),
    resolution: str = Form("720p"),
    keep_original_audio: bool = Form(True),
    character_images: List[UploadFile] = File(default=[]),
    x_gemini_api_key: Optional[str] = Header(default=None),
):
    job_dir = STORAGE_DIR / job_id
    if not job_dir.exists():
        raise HTTPException(status_code=404, detail="Upload job not found. Please upload again.")

    original_files = list(job_dir.glob("original.*"))
    if not original_files:
        raise HTTPException(status_code=404, detail="Original media file missing.")

    original_path = original_files[0]
    info = probe_media(original_path)
    if not info["has_video"]:
        raise HTTPException(status_code=400, detail="Uploaded file is not a video.")

    effective_prompt = (prompt or "").strip()
    if not effective_prompt and not any(f.filename for f in character_images):
        raise HTTPException(
            status_code=400,
            detail="Please upload at least one replacement character image or enter a prompt.",
        )
    if not effective_prompt:
        effective_prompt = (
            "Replace the main character in the video with the character shown in the reference image(s). "
            "Keep everything else the same."
        )

    if len(character_images) > 6:
        raise HTTPException(status_code=400, detail="Maximum 6 reference images are supported.")

    temp_dir = job_dir / f"_swap_{uuid.uuid4().hex[:6]}"
    temp_dir.mkdir(parents=True, exist_ok=True)
    try:
        prepped_video = temp_dir / "prepped.mp4"
        prepare_video_for_omni(original_path, prepped_video, max_duration=15)

        img_paths = []
        for idx, img_file in enumerate(character_images):
            if not img_file.filename:
                continue
            img_ext = Path(img_file.filename).suffix or ".png"
            raw_img = temp_dir / f"raw_character_{idx}{img_ext}"
            opt_img = temp_dir / f"character_{idx}.jpg"
            with raw_img.open("wb") as f:
                shutil.copyfileobj(img_file.file, f)
            optimize_image_for_omni(raw_img, opt_img)
            img_paths.append(opt_img)

        raw_omni_out = temp_dir / "omni_raw.mp4"
        edit_video_character_swap(
            api_key=x_gemini_api_key,
            video_path=prepped_video,
            prompt=effective_prompt,
            output_path=raw_omni_out,
            character_image_paths=img_paths,
            aspect_ratio=aspect_ratio,
            resolution=resolution,
        )

        output_filename = f"charswap_{uuid.uuid4().hex[:6]}.mp4"
        output_path = job_dir / output_filename

        if keep_original_audio and info["has_audio"]:
            extracted_wav = job_dir / "extracted.wav"
            if not extracted_wav.exists():
                extract_audio_wav(original_path, extracted_wav, sample_rate=24000)
            merge_audio_with_video(raw_omni_out, extracted_wav, output_path)
        else:
            shutil.copy2(raw_omni_out, output_path)

        return {
            "job_id": job_id,
            "has_video": True,
            "output_filename": output_filename,
            "output_url": f"/api/files/{job_id}/{output_filename}",
        }
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Character swap failed: {exc}")
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


@app.get("/api/files/{job_id}/{filename}")
def serve_file(job_id: str, filename: str):
    file_path = (STORAGE_DIR / job_id / filename).resolve()
    if not str(file_path).startswith(str(STORAGE_DIR.resolve())) or not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found.")
    return FileResponse(file_path)


FRONTEND_DIST = BASE_DIR.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        candidate = (FRONTEND_DIST / full_path).resolve()
        if full_path and candidate.is_file() and str(candidate).startswith(str(FRONTEND_DIST.resolve())):
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
