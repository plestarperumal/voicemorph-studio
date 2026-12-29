import asyncio
import os
import re
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path
from typing import Optional

import edge_tts
import numpy as np
from PIL import Image

PRESET_VOICES = [
    # --- All 8 Official Tamil Neural Voices (IN / LK / MY / SG) ---
    {
        "id": "ta-IN-ValluvarNeural",
        "name": "Valluvar (Tamil IN)",
        "category": "Tamil",
        "voice": "ta-IN-ValluvarNeural",
        "rate": "+0%",
        "pitch": "+0Hz",
        "description": "Natural Tamil male voice (India).",
    },
    {
        "id": "ta-IN-PallaviNeural",
        "name": "Pallavi (Tamil IN)",
        "category": "Tamil",
        "voice": "ta-IN-PallaviNeural",
        "rate": "+0%",
        "pitch": "+0Hz",
        "description": "Clear Tamil female voice (India).",
    },
    {
        "id": "ta-LK-KumarNeural",
        "name": "Kumar (Tamil LK)",
        "category": "Tamil",
        "voice": "ta-LK-KumarNeural",
        "rate": "+0%",
        "pitch": "+0Hz",
        "description": "Expressive Tamil male voice (Sri Lanka).",
    },
    {
        "id": "ta-LK-SaranyaNeural",
        "name": "Saranya (Tamil LK)",
        "category": "Tamil",
        "voice": "ta-LK-SaranyaNeural",
        "rate": "+0%",
        "pitch": "+0Hz",
        "description": "Warm Tamil female voice (Sri Lanka).",
    },
    {
        "id": "ta-MY-SuryaNeural",
        "name": "Surya (Tamil MY)",
        "category": "Tamil",
        "voice": "ta-MY-SuryaNeural",
        "rate": "+0%",
        "pitch": "+0Hz",
        "description": "Friendly Tamil male voice (Malaysia).",
    },
    {
        "id": "ta-MY-KaniNeural",
        "name": "Kani (Tamil MY)",
        "category": "Tamil",
        "voice": "ta-MY-KaniNeural",
        "rate": "+0%",
        "pitch": "+0Hz",
        "description": "Sweet Tamil female voice (Malaysia).",
    },
    {
        "id": "ta-SG-AnbuNeural",
        "name": "Anbu (Tamil SG)",
        "category": "Tamil",
        "voice": "ta-SG-AnbuNeural",
        "rate": "+0%",
        "pitch": "+0Hz",
        "description": "Steady Tamil male voice (Singapore).",
    },
    {
        "id": "ta-SG-VenbaNeural",
        "name": "Venba (Tamil SG)",
        "category": "Tamil",
        "voice": "ta-SG-VenbaNeural",
        "rate": "+0%",
        "pitch": "+0Hz",
        "description": "Gentle Tamil female voice (Singapore).",
    },
    # --- Expressive Tamil Tones & Character Styles ---
    {
        "id": "ta_comedy_fast",
        "name": "Tamil Comedy / Lively",
        "category": "Tamil",
        "voice": "ta-IN-ValluvarNeural",
        "rate": "+18%",
        "pitch": "+14Hz",
        "description": "Fast, energetic comedy dialogue tone.",
    },
    {
        "id": "ta_monkey_funny",
        "name": "Tamil Funny / Monkey High",
        "category": "Tamil",
        "voice": "ta-IN-ValluvarNeural",
        "rate": "+22%",
        "pitch": "+46Hz",
        "description": "Funny high-pitched cartoon / monkey tone.",
    },
    {
        "id": "ta_mass_deep",
        "name": "Tamil Mass / Deep Trailer",
        "category": "Tamil",
        "voice": "ta-IN-ValluvarNeural",
        "rate": "-10%",
        "pitch": "-22Hz",
        "description": "Deep cinematic movie trailer / mass voice.",
    },
    {
        "id": "ta_villain_monster",
        "name": "Tamil Villain / Monster",
        "category": "Tamil",
        "voice": "ta-IN-ValluvarNeural",
        "rate": "-16%",
        "pitch": "-38Hz",
        "description": "Heavy, scary villain / monster bass voice.",
    },
    {
        "id": "ta_thatha_old",
        "name": "Tamil Thatha (Old Man)",
        "category": "Tamil",
        "voice": "ta-SG-AnbuNeural",
        "rate": "-18%",
        "pitch": "-26Hz",
        "description": "Slow, deep elderly grandfather voice.",
    },
    {
        "id": "ta_paati_old",
        "name": "Tamil Paati (Grandma)",
        "category": "Tamil",
        "voice": "ta-LK-SaranyaNeural",
        "rate": "-16%",
        "pitch": "-14Hz",
        "description": "Gentle, slow grandmother storytelling tone.",
    },
    {
        "id": "ta_child_cute",
        "name": "Tamil Cute Child / Kid",
        "category": "Tamil",
        "voice": "ta-IN-PallaviNeural",
        "rate": "+12%",
        "pitch": "+34Hz",
        "description": "Playful, bright young child voice.",
    },
    {
        "id": "ta_youth_reels",
        "name": "Tamil Youth / Reels",
        "category": "Tamil",
        "voice": "ta-MY-SuryaNeural",
        "rate": "+14%",
        "pitch": "+6Hz",
        "description": "Upbeat social media / Reels creator tone.",
    },
    {
        "id": "ta_story_emotional",
        "name": "Tamil Emotional / Story",
        "category": "Tamil",
        "voice": "ta-IN-PallaviNeural",
        "rate": "-12%",
        "pitch": "-4Hz",
        "description": "Soft, calm storytelling & emotional tone.",
    },
    {
        "id": "ta_news_formal",
        "name": "Tamil News Anchor",
        "category": "Tamil",
        "voice": "ta-IN-ValluvarNeural",
        "rate": "-2%",
        "pitch": "-5Hz",
        "description": "Crisp, clear formal news reader tone.",
    },
    # --- Tirunelveli (Nellai) Tamil Tones ---
    {
        "id": "ta_tirunelveli_male",
        "name": "Tirunelveli Tamil (Male)",
        "category": "Tamil",
        "voice": "ta-IN-ValluvarNeural",
        "rate": "-6%",
        "pitch": "-10Hz",
        "description": "Warm, grounded Nellai / Tirunelveli male tone (use Nellai slang text like 'ஏலே', 'என்னலே').",
    },
    {
        "id": "ta_tirunelveli_female",
        "name": "Tirunelveli Tamil (Female)",
        "category": "Tamil",
        "voice": "ta-IN-PallaviNeural",
        "rate": "-4%",
        "pitch": "-6Hz",
        "description": "Friendly, natural Nellai / Tirunelveli female tone.",
    },
    {
        "id": "ta_tirunelveli_comedy",
        "name": "Tirunelveli Comedy (Lively)",
        "category": "Tamil",
        "voice": "ta-IN-ValluvarNeural",
        "rate": "+10%",
        "pitch": "+6Hz",
        "description": "Playful, expressive Tirunelveli comedy dialogue tone.",
    },
    # --- English & Global Voices ---
    {
        "id": "en-US-GuyNeural",
        "name": "Guy (Deep Male)",
        "category": "Male",
        "voice": "en-US-GuyNeural",
        "rate": "+0%",
        "pitch": "-4Hz",
        "description": "Deep, steady English male neural voice.",
    },
    {
        "id": "en-US-ChristopherNeural",
        "name": "Christopher (Narrator)",
        "category": "Male",
        "voice": "en-US-ChristopherNeural",
        "rate": "-4%",
        "pitch": "-6Hz",
        "description": "Authoritative storytelling male voice.",
    },
    {
        "id": "en-IN-PrabhatNeural",
        "name": "Prabhat (Indian Male)",
        "category": "Male",
        "voice": "en-IN-PrabhatNeural",
        "rate": "+0%",
        "pitch": "+0Hz",
        "description": "Natural Indian English male voice.",
    },
    {
        "id": "en-US-AriaNeural",
        "name": "Aria (Expressive)",
        "category": "Female",
        "voice": "en-US-AriaNeural",
        "rate": "+0%",
        "pitch": "+0Hz",
        "description": "Bright, expressive English female voice.",
    },
    {
        "id": "en-US-JennyNeural",
        "name": "Jenny (Natural)",
        "category": "Female",
        "voice": "en-US-JennyNeural",
        "rate": "+0%",
        "pitch": "+0Hz",
        "description": "Friendly, conversational female voice.",
    },
    {
        "id": "en-IN-NeerjaNeural",
        "name": "Neerja (Indian Female)",
        "category": "Female",
        "voice": "en-IN-NeerjaNeural",
        "rate": "+0%",
        "pitch": "+0Hz",
        "description": "Clear Indian English female voice.",
    },
    {
        "id": "child_comedy",
        "name": "Chipmunk / Child",
        "category": "Character",
        "voice": "ta-IN-PallaviNeural",
        "rate": "+18%",
        "pitch": "+38Hz",
        "description": "Playful high-pitched comic character voice (auto Tamil/English).",
    },
    {
        "id": "deep_villain",
        "name": "Deep Monster / Bass",
        "category": "Character",
        "voice": "ta-IN-ValluvarNeural",
        "rate": "-12%",
        "pitch": "-32Hz",
        "description": "Heavy deep bass character voice (auto Tamil/English).",
    },
]

_WHISPER_PIPE = None
_DETECTOR_PROCESSOR = None
_DETECTOR_MODEL = None

CHARACTER_LABELS = {
    "person",
    "bird",
    "cat",
    "dog",
    "horse",
    "sheep",
    "cow",
    "elephant",
    "bear",
    "zebra",
    "giraffe",
    "teddy bear",
}


def _contains_tamil(text: str) -> bool:
    return bool(re.search(r"[\u0B80-\u0BFF]", text or ""))


def _resolve_preset(voice_id: str) -> dict:
    for p in PRESET_VOICES:
        if p["id"] == voice_id:
            return dict(p)
    return {
        "id": voice_id,
        "voice": voice_id if "Neural" in voice_id else "en-US-GuyNeural",
        "rate": "+0%",
        "pitch": "+0Hz",
    }


async def _edge_tts_to_mp3(text: str, voice: str, rate: str, pitch: str, out_mp3: Path):
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await communicate.save(str(out_mp3))


def synthesize_speech(
    text: str,
    voice_id: str = "ta-IN-ValluvarNeural",
    style: Optional[str] = None,
) -> bytes:
    """Synthesize speech locally/freely via Microsoft Edge Neural TTS (100% free, unlimited, no API key)."""
    preset = _resolve_preset(voice_id)
    voice = preset["voice"]
    rate = preset.get("rate", "+0%")
    pitch = preset.get("pitch", "+0Hz")

    # Auto-switch to Tamil voice if Tamil script is entered on an English-only preset
    if _contains_tamil(text) and not voice.startswith("ta-"):
        female_hint = any(k in voice.lower() for k in ("aria", "jenny", "neerja", "pallavi", "saranya"))
        voice = "ta-IN-PallaviNeural" if female_hint else "ta-IN-ValluvarNeural"
    elif not _contains_tamil(text) and voice_id in ("child_comedy", "deep_villain"):
        voice = "en-US-AriaNeural" if voice_id == "child_comedy" else "en-US-GuyNeural"

    if style:
        s = style.lower()
        if "fast" in s or "energetic" in s or "cheerful" in s:
            rate = "+15%"
        elif "calm" in s or "soothing" in s or "slow" in s or "dramatic" in s:
            rate = "-10%"
        if "deep" in s or "robot" in s:
            pitch = "-18Hz"
        elif "high" in s or "child" in s:
            pitch = "+22Hz"

    with tempfile.TemporaryDirectory() as tmp:
        mp3_path = Path(tmp) / "tts.mp3"
        wav_path = Path(tmp) / "tts.wav"
        asyncio.run(_edge_tts_to_mp3(text.strip(), voice, rate, pitch, mp3_path))
        cmd = [
            "ffmpeg",
            "-y",
            "-i", str(mp3_path),
            "-ar", "24000",
            "-ac", "1",
            "-c:a", "pcm_s16le",
            str(wav_path),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0 or not wav_path.exists():
            raise RuntimeError(f"FFmpeg TTS conversion failed: {res.stderr.strip()}")
        return wav_path.read_bytes()


def _get_whisper_pipeline():
    global _WHISPER_PIPE
    if _WHISPER_PIPE is None:
        from transformers import pipeline

        _WHISPER_PIPE = pipeline(
            "automatic-speech-recognition",
            model="openai/whisper-small",
            device=-1,
        )
    return _WHISPER_PIPE


def transcribe_audio(audio_path: Path) -> str:
    """Transcribe speech offline using local Whisper-Small (free, unlimited, supports Tamil + 99 languages)."""
    try:
        pipe = _get_whisper_pipeline()
        result = pipe(str(audio_path), return_timestamps=False)
        return (result.get("text") or "").strip()
    except Exception:
        return ""


def _get_detector():
    global _DETECTOR_PROCESSOR, _DETECTOR_MODEL
    if _DETECTOR_PROCESSOR is None or _DETECTOR_MODEL is None:
        from transformers import AutoImageProcessor, AutoModelForObjectDetection

        model_id = "hustvl/yolos-tiny"
        _DETECTOR_PROCESSOR = AutoImageProcessor.from_pretrained(model_id)
        _DETECTOR_MODEL = AutoModelForObjectDetection.from_pretrained(model_id)
        _DETECTOR_MODEL.eval()
    return _DETECTOR_PROCESSOR, _DETECTOR_MODEL


def detect_characters_in_frame(frame_path: Path, threshold: float = 0.45) -> list[dict]:
    """Detect characters (people/animals) locally using YOLOS-Tiny (free, unlimited, no API key)."""
    import torch

    processor, model = _get_detector()
    image = Image.open(frame_path).convert("RGB")
    w, h = image.size

    inputs = processor(images=image, return_tensors="pt")
    with torch.no_grad():
        outputs = model(**inputs)

    target_sizes = torch.tensor([[h, w]])
    results = processor.post_process_object_detection(
        outputs, threshold=threshold, target_sizes=target_sizes
    )[0]

    items = []
    for score, label_idx, box in zip(results["scores"], results["labels"], results["boxes"]):
        raw_label = model.config.id2label[int(label_idx)].lower()
        if raw_label not in CHARACTER_LABELS:
            continue
        x1, y1, x2, y2 = [float(v) for v in box.tolist()]
        # Convert to normalized 0-1000 [ymin, xmin, ymax, xmax]
        ymin = max(0, min(1000, int((y1 / h) * 1000)))
        xmin = max(0, min(1000, int((x1 / w) * 1000)))
        ymax = max(0, min(1000, int((y2 / h) * 1000)))
        xmax = max(0, min(1000, int((x2 / w) * 1000)))
        if ymax <= ymin or xmax <= xmin:
            continue
        items.append({
            "score": float(score),
            "raw_label": raw_label,
            "box_2d": [ymin, xmin, ymax, xmax],
            "cx": (xmin + xmax) / 2.0,
        })

    # Sort left-to-right for consistent labeling
    items.sort(key=lambda d: d["cx"])
    items = items[:6]

    cleaned = []
    for idx, it in enumerate(items):
        pos = "Left" if len(items) > 1 and idx == 0 else ("Right" if len(items) > 1 and idx == len(items) - 1 else f"#{idx + 1}")
        pretty = f"{it['raw_label'].title()} ({pos})" if len(items) > 1 else it["raw_label"].title()
        cleaned.append({
            "label": pretty,
            "box_2d": it["box_2d"],
        })
    return cleaned


def _overlay_rgba(frame_bgr: np.ndarray, overlay_pil: Image.Image, box_xyxy: tuple[int, int, int, int]) -> np.ndarray:
    """Alpha-blend a replacement character image onto frame_bgr within box_xyxy."""
    x1, y1, x2, y2 = box_xyxy
    bw = max(1, x2 - x1)
    bh = max(1, y2 - y1)
    fh, fw = frame_bgr.shape[:2]

    # Slightly expand box for natural coverage
    pad_x = int(bw * 0.08)
    pad_y = int(bh * 0.08)
    x1 = max(0, x1 - pad_x)
    y1 = max(0, y1 - pad_y)
    x2 = min(fw, x2 + pad_x)
    y2 = min(fh, y2 + pad_y)
    tw = max(1, x2 - x1)
    th = max(1, y2 - y1)

    ov = overlay_pil.convert("RGBA").resize((tw, th), Image.Resampling.LANCZOS)
    ov_np = np.array(ov)
    rgb = ov_np[:, :, :3][:, :, ::-1]  # RGB -> BGR
    alpha = (ov_np[:, :, 3:4].astype(np.float32)) / 255.0

    # If the image is fully opaque (e.g., JPG), apply soft rounded-edge vignette mask
    if float(alpha.min()) > 0.98:
        yy, xx = np.mgrid[0:th, 0:tw]
        cx, cy = tw / 2.0, th / 2.0
        rx, ry = tw / 2.0, th / 2.0
        dist = ((xx - cx) / max(rx, 1.0)) ** 2 + ((yy - cy) / max(ry, 1.0)) ** 2
        soft = np.clip((1.0 - dist) * 4.0, 0.0, 1.0)[:, :, None]
        alpha = soft.astype(np.float32)

    roi = frame_bgr[y1:y2, x1:x2].astype(np.float32)
    blended = rgb.astype(np.float32) * alpha + roi * (1.0 - alpha)
    frame_bgr[y1:y2, x1:x2] = blended.astype(np.uint8)
    return frame_bgr


def _match_boxes(prev_boxes: list[tuple[int, int, int, int]], new_boxes: list[tuple[int, int, int, int]]) -> list[tuple[int, int, int, int]]:
    """Greedily match new detected boxes to previous boxes by center distance."""
    if not new_boxes:
        return prev_boxes
    matched = []
    used = set()
    for px1, py1, px2, py2 in prev_boxes:
        pcx, pcy = (px1 + px2) / 2.0, (py1 + py2) / 2.0
        best_i = None
        best_d = 1e12
        for i, (nx1, ny1, nx2, ny2) in enumerate(new_boxes):
            if i in used:
                continue
            ncx, ncy = (nx1 + nx2) / 2.0, (ny1 + ny2) / 2.0
            d = (ncx - pcx) ** 2 + (ncy - pcy) ** 2
            if d < best_d:
                best_d = d
                best_i = i
        if best_i is not None:
            used.add(best_i)
            matched.append(new_boxes[best_i])
        else:
            matched.append((px1, py1, px2, py2))
    return matched


def swap_characters_local(
    video_path: Path,
    replacement_items: list[dict],
    output_video_path: Path,
    detect_every_n: int = 10,
) -> Path:
    """
    Free, unlimited, local character replacement using YOLOS-Tiny tracking + OpenCV alpha compositing.
    replacement_items: [{"box_2d": [ymin, xmin, ymax, xmax], "image_path": Path}, ...]
    """
    import cv2
    import torch

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError("Could not open input video.")

    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    processor, model = _get_detector()

    # Initialize pixel boxes & loaded replacement PIL images
    tracked_boxes = []
    overlays = []
    for item in replacement_items:
        ymin, xmin, ymax, xmax = item["box_2d"]
        x1 = int((xmin / 1000.0) * width)
        y1 = int((ymin / 1000.0) * height)
        x2 = int((xmax / 1000.0) * width)
        y2 = int((ymax / 1000.0) * height)
        tracked_boxes.append((x1, y1, x2, y2))
        overlays.append(Image.open(item["image_path"]).convert("RGBA"))

    tmp_avi = output_video_path.parent / f"_raw_{uuid.uuid4().hex[:6]}.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(tmp_avi), fourcc, fps, (width, height))

    frame_idx = 0
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            if frame_idx > 0 and frame_idx % detect_every_n == 0:
                rgb_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                inputs = processor(images=rgb_pil, return_tensors="pt")
                with torch.no_grad():
                    outputs = model(**inputs)
                target_sizes = torch.tensor([[height, width]])
                res = processor.post_process_object_detection(
                    outputs, threshold=0.45, target_sizes=target_sizes
                )[0]
                det_boxes = []
                for label_idx, box in zip(res["labels"], res["boxes"]):
                    if model.config.id2label[int(label_idx)].lower() in CHARACTER_LABELS:
                        bx1, by1, bx2, by2 = [int(v) for v in box.tolist()]
                        det_boxes.append((bx1, by1, bx2, by2))
                if det_boxes:
                    new_matched = _match_boxes(tracked_boxes, det_boxes)
                    # Exponential smoothing to eliminate jitter
                    smoothed = []
                    for (ox1, oy1, ox2, oy2), (nx1, ny1, nx2, ny2) in zip(tracked_boxes, new_matched):
                        smoothed.append((
                            int(0.4 * ox1 + 0.6 * nx1),
                            int(0.4 * oy1 + 0.6 * ny1),
                            int(0.4 * ox2 + 0.6 * nx2),
                            int(0.4 * oy2 + 0.6 * ny2),
                        ))
                    tracked_boxes = smoothed

            for box, ov in zip(tracked_boxes, overlays):
                frame = _overlay_rgba(frame, ov, box)

            writer.write(frame)
            frame_idx += 1
    finally:
        cap.release()
        writer.release()

    # Re-encode to browser-friendly H.264 MP4
    cmd = [
        "ffmpeg",
        "-y",
        "-i", str(tmp_avi),
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(output_video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    tmp_avi.unlink(missing_ok=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg video encode failed: {res.stderr.strip()}")
    return output_video_path
