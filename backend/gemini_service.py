import base64
import json
import os
import re
import time
from pathlib import Path
from google import genai
from google.genai import types

PRESET_VOICES = [
    {
        "id": "Charon",
        "name": "Charon",
        "category": "Male",
        "voice": "Charon",
        "default_style": "clear, deep, and informative",
        "description": "Deep, steady, and informative male studio voice.",
    },
    {
        "id": "Orus",
        "name": "Orus",
        "category": "Male",
        "voice": "Orus",
        "default_style": "firm, confident, and authoritative",
        "description": "Strong, firm male voice ideal for narration and announcements.",
    },
    {
        "id": "Algenib",
        "name": "Algenib",
        "category": "Male",
        "voice": "Algenib",
        "default_style": "gravelly, cinematic, and dramatic",
        "description": "Textured, gravelly male voice with cinematic presence.",
    },
    {
        "id": "Fenrir",
        "name": "Fenrir",
        "category": "Male",
        "voice": "Fenrir",
        "default_style": "energetic, excitable, and expressive",
        "description": "Dynamic, high-energy male voice for engaging content.",
    },
    {
        "id": "Zephyr",
        "name": "Zephyr",
        "category": "Female",
        "voice": "Zephyr",
        "default_style": "bright, clear, and engaging",
        "description": "Bright, crisp female studio voice.",
    },
    {
        "id": "Aoede",
        "name": "Aoede",
        "category": "Female",
        "voice": "Aoede",
        "default_style": "breezy, natural, and conversational",
        "description": "Natural, breezy female voice for everyday speech.",
    },
    {
        "id": "Sulafat",
        "name": "Sulafat",
        "category": "Female",
        "voice": "Sulafat",
        "default_style": "warm, empathetic, and expressive",
        "description": "Warm, rich female voice with natural emotion.",
    },
    {
        "id": "Vindemiatrix",
        "name": "Vindemiatrix",
        "category": "Female",
        "voice": "Vindemiatrix",
        "default_style": "gentle, calm, and soothing",
        "description": "Soft, gentle female voice for calm storytelling.",
    },
    {
        "id": "Leda",
        "name": "Leda",
        "category": "Character",
        "voice": "Leda",
        "default_style": "youthful, bright, and lively",
        "description": "Youthful, spirited voice.",
    },
    {
        "id": "Puck",
        "name": "Puck",
        "category": "Character",
        "voice": "Puck",
        "default_style": "upbeat, playful, and mischievous",
        "description": "Playful, upbeat character voice.",
    },
    {
        "id": "Gacrux",
        "name": "Gacrux",
        "category": "Character",
        "voice": "Gacrux",
        "default_style": "mature, wise, and measured",
        "description": "Mature, seasoned narrator voice.",
    },
    {
        "id": "robot_ai",
        "name": "Cyber AI (Robot)",
        "category": "Character",
        "voice": "Orus",
        "default_style": "monotone, synthetic, robotic AI assistant with crisp mechanical cadence",
        "description": "Futuristic AI / robotic vocal delivery.",
    },
]

CONSENT_STATEMENT = (
    "I am the owner of this voice and I consent to Google using this voice "
    "to create a synthetic voice model."
)


def get_client(api_key: str | None = None) -> genai.Client:
    """Create a Gemini API client configured for v1beta."""
    key = (api_key or "").strip() or os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise ValueError(
            "GEMINI_API_KEY is missing. Set it in backend/.env or enter it in the app settings."
        )
    return genai.Client(api_key=key, http_options={"api_version": "v1beta"})


def transcribe_audio(client: genai.Client, audio_path: Path) -> str:
    """Transcribe speech from an audio file using gemini-3.5-transcribe."""
    uploaded = client.files.upload(file=str(audio_path))
    response = client.interactions.create(
        model="gemini-3.5-transcribe",
        input=[
            {
                "type": "audio",
                "uri": uploaded.uri,
                "mime_type": uploaded.mime_type or "audio/wav",
            }
        ],
    )
    text = (response.output_text or "").strip()
    return text


def synthesize_speech(
    client: genai.Client,
    text: str,
    voice: str,
    style: str | None = None,
    model: str = "gemini-3.8-flash-tts",
) -> bytes:
    """Synthesize speech WAV bytes from text using Gemini 3.8 TTS."""
    content_item: dict = {
        "type": "text",
        "text": text,
    }
    if style and style.strip():
        content_item["annotations"] = [
            {
                "type": "speech_metadata",
                "style": style.strip(),
            }
        ]

    interaction = client.interactions.create(
        model=model,
        input=[
            {
                "type": "user_input",
                "content": [content_item],
            }
        ],
        response_format={"type": "audio"},
        generation_config={
            "speech_config": [
                {"voice": voice},
            ]
        },
    )

    if not interaction.output_audio or not interaction.output_audio.data:
        raise RuntimeError("Gemini TTS did not return any audio data.")

    return base64.b64decode(interaction.output_audio.data)


def create_designed_voice(
    client: genai.Client,
    display_name: str,
    prompt: str,
    gender: str | None = None,
    language_code: str = "en-US",
) -> dict:
    """Create a custom voice persona from a natural language description."""
    voice_payload: dict = {
        "model": "gemini-3.8-flash-tts",
        "type": "prompted",
        "display_name": display_name,
        "language_code": language_code,
        "prompted": {"input": prompt},
    }
    if gender and gender in ("male", "female", "neutral"):
        voice_payload["gender"] = gender

    created = client.voices.create(store=True, voice=voice_payload)
    sample_b64 = None
    if getattr(created, "sample_audio", None) and getattr(created.sample_audio, "data", None):
        sample_b64 = created.sample_audio.data

    return {
        "id": created.id,
        "display_name": getattr(created, "display_name", display_name),
        "type": "prompted",
        "sample_audio_b64": sample_b64,
    }


def create_replicated_voice(
    client: genai.Client,
    display_name: str,
    source_wav_path: Path,
    consent_wav_path: Path,
) -> dict:
    """Create a replicated voice from reference audio and consent audio (24kHz mono WAV)."""
    source_b64 = base64.b64encode(source_wav_path.read_bytes()).decode("utf-8")
    consent_b64 = base64.b64encode(consent_wav_path.read_bytes()).decode("utf-8")

    replicated = client.voices.create(
        store=True,
        voice={
            "model": "gemini-3.8-flash-tts",
            "type": "replicated",
            "display_name": display_name,
            "replicated": {
                "source_audio": {
                    "mime_type": "audio/wav",
                    "data": source_b64,
                },
                "consent_audio": {
                    "mime_type": "audio/wav",
                    "data": consent_b64,
                },
            },
        },
    )

    return {
        "id": replicated.id,
        "display_name": getattr(replicated, "display_name", display_name),
        "type": "replicated",
    }


def clone_voice_free(
    client: genai.Client,
    display_name: str,
    source_wav_path: Path,
) -> dict:
    """Analyze an uploaded voice sample with Gemini 4 and create a matching Voice Design persona (Free Tier compatible)."""
    uploaded = client.files.upload(file=str(source_wav_path))
    analysis = client.interactions.create(
        model="gemini-4-hydrogen",
        input=[
            {
                "type": "user_input",
                "content": [
                    {
                        "type": "audio",
                        "uri": uploaded.uri,
                        "mime_type": uploaded.mime_type or "audio/wav",
                    },
                    {
                        "type": "text",
                        "text": (
                            "Analyze the speaker's voice in this audio clip. "
                            "First line: output ONLY one word for perceived gender: male, female, or neutral. "
                            "Second line: output a concise 1-2 sentence voice design description covering "
                            "age range, pitch, vocal timbre/texture, regional accent, and speaking cadence."
                        ),
                    },
                ],
            }
        ],
    )

    raw_text = (analysis.output_text or "").strip()
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    gender = "neutral"
    description = raw_text
    if lines:
        first = lines[0].lower().strip(".:")
        if first in ("male", "female", "neutral"):
            gender = first
            description = " ".join(lines[1:]).strip() or f"A {gender} voice matching the reference speaker."

    designed = create_designed_voice(
        client=client,
        display_name=display_name,
        prompt=description,
        gender=gender,
    )
    designed["voice_profile"] = description
    designed["mode"] = "free_ai_match"
    return designed


def _upload_and_wait_active(client: genai.Client, file_path: Path, mime_type: str | None = None):
    """Upload a file to Gemini Files API and poll until ACTIVE."""
    config = {"mime_type": mime_type} if mime_type else None
    uploaded = client.files.upload(file=str(file_path), config=config)
    for _ in range(60):
        state = getattr(getattr(uploaded, "state", None), "name", None) or str(
            getattr(uploaded, "state", "")
        )
        if state == "ACTIVE":
            return uploaded
        if state == "FAILED":
            raise RuntimeError(f"File processing failed for {file_path.name}")
        time.sleep(2)
        uploaded = client.files.get(name=uploaded.name)
    raise RuntimeError(f"Timed out waiting for {file_path.name} to become ACTIVE.")


def edit_video_character_swap(
    api_key: str | None,
    video_path: Path,
    prompt: str,
    output_path: Path,
    character_image_paths: list[Path] | None = None,
    aspect_ratio: str = "9:16",
    resolution: str = "720p",
) -> Path:
    """Use Gemini Omni 1.2 Flash to swap/edit a character in an uploaded video from a prompt + optional reference images (up to 6)."""
    key = (api_key or "").strip() or os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise ValueError(
            "GEMINI_API_KEY is missing. Set it in backend/.env or enter it in the app settings."
        )

    client = genai.Client(
        api_key=key,
        http_options=types.HttpOptions(api_version="v1beta", timeout=180_000),
    )

    vid_file = _upload_and_wait_active(client, video_path, "video/mp4")
    input_parts = [
        {
            "type": "video",
            "uri": vid_file.uri,
            "mime_type": getattr(vid_file, "mime_type", None) or "video/mp4",
        }
    ]

    for img_path in (character_image_paths or [])[:6]:
        img_file = _upload_and_wait_active(client, img_path)
        input_parts.append(
            {
                "type": "image",
                "uri": img_file.uri,
                "mime_type": getattr(img_file, "mime_type", None) or "image/png",
            }
        )

    input_parts.append({"type": "text", "text": prompt.strip()})

    try:
        interaction = client.interactions.create(
            model="gemini-omni-1.2-flash",
            input=input_parts,
            response_format={
                "type": "video",
                "delivery": "uri",
                "aspect_ratio": aspect_ratio,
                "resolution": resolution,
            },
        )
    except Exception as exc:
        msg = str(exc)
        if "timeout" in msg.lower() or "timed out" in msg.lower():
            raise RuntimeError(
                "Gemini Omni 1.2 Flash timed out. Note: gemini-omni-1.2-flash requires a Paid Tier Gemini API key "
                "(not available on Free Tier). Try upgrading at https://ai.dev/rate-limit or use Google AI Studio."
            )
        raise

    output_video = getattr(interaction, "output_video", None)
    if not output_video or not getattr(output_video, "uri", None):
        raise RuntimeError(
            "Gemini Omni Flash returned no video output. "
            "Note: video-to-video editing requires a supported region and a video <= 15s."
        )

    video_bytes = client.files.download(file=output_video.uri)
    output_path.write_bytes(video_bytes)
    return output_path


def detect_characters_in_frame(client: genai.Client, frame_path: Path) -> list[dict]:
    """Detect distinct characters/people/animals in a video frame and return labels + normalized [ymin, xmin, ymax, xmax] boxes."""
    img_b64 = base64.b64encode(frame_path.read_bytes()).decode("utf-8")
    response = client.interactions.create(
        model="gemini-3.5-flash-lite",
        input=[
            {
                "type": "user_input",
                "content": [
                    {
                        "type": "image",
                        "data": img_b64,
                        "mime_type": "image/jpeg",
                    },
                    {
                        "type": "text",
                        "text": (
                            "Detect every distinct person, child, animal, or main character visible in this image "
                            "(up to 6 characters). Return ONLY a valid JSON array with no markdown or extra text. "
                            "Each item must have: "
                            "\"label\" (short 2-5 word description, e.g. \"Boy in yellow shirt\", \"Girl in white shirt\") "
                            "and \"box_2d\" ([ymin, xmin, ymax, xmax] integers normalized 0 to 1000)."
                        ),
                    },
                ],
            }
        ],
    )

    raw = (response.output_text or "").strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.MULTILINE).strip()
    try:
        items = json.loads(raw)
        if not isinstance(items, list):
            return []
        cleaned = []
        for item in items[:6]:
            if isinstance(item, dict) and "label" in item and "box_2d" in item:
                box = item["box_2d"]
                if isinstance(box, list) and len(box) == 4:
                    cleaned.append({
                        "label": str(item["label"]).strip(),
                        "box_2d": [int(v) for v in box],
                    })
        return cleaned
    except Exception:
        return []


def list_custom_voices(client: genai.Client) -> list[dict]:
    """List user's stored custom voices (replicated and prompted)."""
    response = client.voices.list(type_=["replicated", "prompted"], page_size=50)
    voices = []
    for v in response.voices or []:
        voices.append(
            {
                "id": v.id,
                "display_name": getattr(v, "display_name", v.id),
                "type": getattr(v, "type", "custom"),
                "gender": getattr(v, "gender", None),
                "description": getattr(v, "description", None),
            }
        )
    return voices
