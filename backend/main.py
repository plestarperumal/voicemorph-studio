import json
import shutil
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel

from free_ai_service import (
    PRESET_VOICES,
    detect_characters_in_frame,
    swap_characters_local,
    synthesize_speech,
    transcribe_audio,
)
from local_voice_cloner import (
    convert_audio_with_local_voice,
    create_local_cloned_voice,
    delete_local_voice,
    list_local_voices,
)
from media_utils import (
    apply_voice_effect,
    extract_audio_wav,
    extract_video_frame,
    merge_audio_with_video,
    probe_media,
    upscale_video_only,
)

BASE_DIR = Path(__file__).resolve().parent
STORAGE_DIR = BASE_DIR / "storage" / "jobs"
PREVIEW_DIR = BASE_DIR / "storage" / "previews"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="VoiceMorph Studio API (100% Free & Unlimited)", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ConvertRequest(BaseModel):
    job_id: str
    transcript: str = ""
    voice_id: str
    style: Optional[str] = None
    direct_transfer: bool = False
    fx_pitch: float = 0.0
    fx_tempo: float = 1.0
    fx_preset: str = "none"
    video_resolution: str = "original"


class CustomPreviewRequest(BaseModel):
    text: str
    style: Optional[str] = None


class UpscaleRequest(BaseModel):
    job_id: str
    video_resolution: str = "1080p"


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "mode": "free_unlimited",
        "google_api": False,
    }


@app.get("/api/voices/presets")
def get_presets():
    return {
        "presets": PRESET_VOICES,
    }


@app.get("/api/voices/custom")
def get_custom_voices():
    return {"voices": list_local_voices()}


@app.post("/api/voices/replicate")
async def replicate_voice(
    display_name: str = Form(...),
    source_audio: UploadFile = File(...),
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
        return create_local_cloned_voice(
            display_name=display_name.strip() or "My Exact Cloned Voice",
            source_wav_path=wav_source,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Voice cloning failed: {exc}")
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


@app.delete("/api/voices/{voice_id}")
def delete_custom_voice(voice_id: str):
    if voice_id.startswith("local_"):
        deleted = delete_local_voice(voice_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Local voice not found.")
        return {"deleted": True, "id": voice_id}
    raise HTTPException(status_code=404, detail="Voice not found.")


@app.get("/api/voices/{voice_id}/preview")
def preview_voice(voice_id: str):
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
        sample_text = (
            "ஏலே! இது திருநெல்வேலி தமிழ் குரல் மாதிரில!"
            if voice_id.startswith("ta_tirunelveli")
            else "வணக்கம்! இது என் தமிழ் குரல் மாதிரி."
            if voice_id.startswith("ta")
            else "Hello! This is a preview of how my voice sounds in VoiceMorph Studio."
        )
        wav_bytes = synthesize_speech(text=sample_text, voice_id=voice_id)
        preview_path.write_bytes(wav_bytes)
        return FileResponse(preview_path, media_type="audio/wav")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Preview failed: {exc}")


@app.post("/api/voices/{voice_id}/preview")
def preview_voice_with_text(voice_id: str, req: CustomPreviewRequest):
    text = (req.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Please enter text to preview.")

    temp_dir = STORAGE_DIR / f"_prev_{uuid.uuid4().hex[:8]}"
    temp_dir.mkdir(parents=True, exist_ok=True)
    try:
        if voice_id.startswith("local_"):
            wav_bytes = synthesize_speech(text=text, voice_id="ta-IN-ValluvarNeural", style=req.style)
            raw_path = temp_dir / "tts_raw.wav"
            out_path = temp_dir / "tts_cloned.wav"
            raw_path.write_bytes(wav_bytes)
            convert_audio_with_local_voice(raw_path, voice_id, out_path)
            return Response(content=out_path.read_bytes(), media_type="audio/wav")

        wav_bytes = synthesize_speech(text=text, voice_id=voice_id, style=req.style)
        return Response(content=wav_bytes, media_type="audio/wav")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Custom text preview failed: {exc}")
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


@app.post("/api/transcribe")
def upload_and_transcribe(file: UploadFile = File(...)):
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
            transcript = transcribe_audio(extracted_wav)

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
    except Exception as exc:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Upload failed: {exc}")


@app.post("/api/convert")
def convert_voice(req: ConvertRequest):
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
                if not req.transcript.strip():
                    raise HTTPException(status_code=400, detail="Please enter text in Step 1.")
                wav_bytes = synthesize_speech(
                    text=req.transcript,
                    voice_id="ta-IN-ValluvarNeural",
                    style=req.style,
                )
                tts_raw_path = job_dir / "tts_raw.wav"
                tts_raw_path.write_bytes(wav_bytes)
                convert_audio_with_local_voice(tts_raw_path, req.voice_id, tts_wav_path)
        else:
            if not req.transcript.strip():
                raise HTTPException(status_code=400, detail="Please enter text in Step 1.")
            wav_bytes = synthesize_speech(
                text=req.transcript,
                voice_id=req.voice_id,
                style=req.style,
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
    except HTTPException:
        raise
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
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Video upscale failed: {exc}")


@app.post("/api/video/analyze-characters")
def analyze_video_characters(job_id: str = Form(...)):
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
        ts = min(1.5, (info["duration"] or 3.0) / 3.0)
        frame_path = job_dir / "preview_frame.jpg"
        extract_video_frame(original_path, frame_path, timestamp_sec=ts)

        detected = detect_characters_in_frame(frame_path)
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
                "box_2d": item["box_2d"],
                "thumbnail_url": f"/api/files/{job_id}/{char_filename}",
            })

        (job_dir / "characters.json").write_text(json.dumps(characters, indent=2), encoding="utf-8")

        return {
            "job_id": job_id,
            "frame_url": f"/api/files/{job_id}/preview_frame.jpg",
            "characters": characters,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Character detection failed: {exc}")


@app.post("/api/video/character-swap")
def character_swap_video(
    job_id: str = Form(...),
    prompt: str = Form(""),
    aspect_ratio: str = Form("9:16"),
    resolution: str = Form("original"),
    keep_original_audio: bool = Form(True),
    character_ids: str = Form("[]"),
    character_images: List[UploadFile] = File(default=[]),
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

    valid_uploads = [f for f in character_images if f.filename]
    if not valid_uploads:
        raise HTTPException(
            status_code=400,
            detail="Please upload at least one replacement character image (click + next to a detected character).",
        )

    temp_dir = job_dir / f"_swap_{uuid.uuid4().hex[:6]}"
    temp_dir.mkdir(parents=True, exist_ok=True)
    try:
        # Load saved character bounding boxes from analyze-characters
        chars_file = job_dir / "characters.json"
        saved_chars = json.loads(chars_file.read_text(encoding="utf-8")) if chars_file.exists() else []
        chars_by_id = {c["id"]: c for c in saved_chars}

        try:
            mapped_ids = json.loads(character_ids) if character_ids else []
        except Exception:
            mapped_ids = []

        replacement_items = []
        for idx, img_file in enumerate(valid_uploads[:6]):
            img_ext = Path(img_file.filename).suffix or ".png"
            img_path = temp_dir / f"rep_{idx}{img_ext}"
            with img_path.open("wb") as f:
                shutil.copyfileobj(img_file.file, f)

            cid = mapped_ids[idx] if idx < len(mapped_ids) else None
            if cid and cid in chars_by_id:
                box = chars_by_id[cid]["box_2d"]
            elif idx < len(saved_chars):
                box = saved_chars[idx]["box_2d"]
            else:
                box = [150, 200, 850, 800]

            replacement_items.append({"box_2d": box, "image_path": img_path})

        raw_out = temp_dir / "swapped_no_audio.mp4"
        swap_characters_local(
            video_path=original_path,
            replacement_items=replacement_items,
            output_video_path=raw_out,
        )

        output_filename = f"charswap_{uuid.uuid4().hex[:6]}.mp4"
        output_path = job_dir / output_filename

        if keep_original_audio and info["has_audio"]:
            extracted_wav = job_dir / "extracted.wav"
            if not extracted_wav.exists():
                extract_audio_wav(original_path, extracted_wav, sample_rate=24000)
            merge_audio_with_video(
                raw_out,
                extracted_wav,
                output_path,
                upscale_resolution=resolution if resolution in ("720p", "1080p", "4k") else None,
            )
        elif resolution in ("720p", "1080p", "4k"):
            upscale_video_only(raw_out, output_path, resolution)
        else:
            shutil.copy2(raw_out, output_path)

        return {
            "job_id": job_id,
            "has_video": True,
            "output_filename": output_filename,
            "output_url": f"/api/files/{job_id}/{output_filename}",
        }
    except HTTPException:
        raise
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
