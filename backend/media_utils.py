import json
import shutil
import subprocess
from pathlib import Path


def probe_media(file_path: Path) -> dict:
    """Inspect a media file using ffprobe to determine streams and duration."""
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(file_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {result.stderr.strip()}")

    data = json.loads(result.stdout or "{}")
    streams = data.get("streams", [])
    has_video = any(s.get("codec_type") == "video" for s in streams)
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    duration_raw = data.get("format", {}).get("duration")
    duration = float(duration_raw) if duration_raw is not None else None

    return {
        "has_video": has_video,
        "has_audio": has_audio,
        "duration": duration,
    }


def extract_audio_wav(
    input_path: Path,
    output_path: Path,
    sample_rate: int = 24000,
    max_duration: int | None = None,
) -> Path:
    """Extract mono 16-bit PCM WAV audio from any audio or video file."""
    cmd = [
        "ffmpeg",
        "-y",
        "-i", str(input_path),
        "-vn",
        "-ac", "1",
        "-ar", str(sample_rate),
        "-c:a", "pcm_s16le",
    ]
    if max_duration is not None:
        cmd.extend(["-t", str(max_duration)])
    cmd.append(str(output_path))

    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg audio extraction failed: {result.stderr.strip()}")
    return output_path


def _build_upscale_filter(resolution: str) -> str | None:
    """Return an FFmpeg Lanczos + sharpen video filter preserving aspect ratio (landscape or portrait)."""
    target_map = {
        "720p": 720,
        "1080p": 1080,
        "4k": 2160,
    }
    short_side = target_map.get((resolution or "").lower())
    if not short_side:
        return None
    return (
        f"scale='if(gte(iw,ih),-2,{short_side})':'if(gte(iw,ih),{short_side},-2)':flags=lanczos,"
        "unsharp=5:5:0.8:3:3:0.4"
    )


def merge_audio_with_video(
    video_path: Path,
    audio_path: Path,
    output_path: Path,
    upscale_resolution: str | None = None,
) -> Path:
    """Replace the audio track of a video with a new WAV audio file, optionally upscaling video."""
    vf = _build_upscale_filter(upscale_resolution or "")
    cmd = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-i", str(audio_path),
    ]
    if vf:
        cmd.extend([
            "-vf", vf,
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "18",
            "-pix_fmt", "yuv420p",
        ])
    else:
        cmd.extend(["-c:v", "copy"])

    cmd.extend([
        "-c:a", "aac",
        "-b:a", "192k",
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-movflags", "+faststart",
        str(output_path),
    ])
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg video merge failed: {result.stderr.strip()}")
    return output_path


def upscale_video_only(
    video_path: Path,
    output_path: Path,
    upscale_resolution: str,
) -> Path:
    """Upscale a video to 720p, 1080p, or 4k while keeping its original audio."""
    vf = _build_upscale_filter(upscale_resolution)
    if not vf:
        raise ValueError("Invalid resolution. Choose 720p, 1080p, or 4k.")
    cmd = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-vf", vf,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        "-movflags", "+faststart",
        str(output_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg video upscale failed: {result.stderr.strip()}")
    return output_path


def prepare_video_for_omni(
    input_video: Path,
    output_video: Path,
    max_duration: int = 15,
) -> Path:
    """Trim/normalize a video to <=15s, max 720p, 24fps MP4 for fast Gemini Omni 1.2 Flash editing."""
    cmd = [
        "ffmpeg",
        "-y",
        "-i", str(input_video),
        "-t", str(max_duration),
        "-vf", "scale='if(gte(iw,ih),min(1280,iw),-2)':'if(gte(iw,ih),-2,min(1280,ih))',fps=24",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        str(output_video),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg omni prep failed: {result.stderr.strip()}")
    return output_video


def optimize_image_for_omni(input_image: Path, output_image: Path) -> Path:
    """Resize large reference images to max 1024px JPEG for fast upload."""
    cmd = [
        "ffmpeg",
        "-y",
        "-i", str(input_image),
        "-vf", "scale='min(1024,iw)':-2",
        "-q:v", "3",
        str(output_image),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        shutil.copy2(input_image, output_image)
    return output_image


def extract_video_frame(
    video_path: Path,
    output_jpg: Path,
    timestamp_sec: float = 1.0,
) -> Path:
    """Extract a single representative JPEG frame from a video."""
    cmd = [
        "ffmpeg",
        "-y",
        "-ss", f"{max(0.0, timestamp_sec):.2f}",
        "-i", str(video_path),
        "-frames:v", "1",
        "-q:v", "2",
        str(output_jpg),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0 or not output_jpg.exists():
        # Fallback to first frame
        cmd_fallback = [
            "ffmpeg", "-y", "-i", str(video_path), "-frames:v", "1", "-q:v", "2", str(output_jpg)
        ]
        res2 = subprocess.run(cmd_fallback, capture_output=True, text=True, check=False)
        if res2.returncode != 0:
            raise RuntimeError(f"ffmpeg frame extraction failed: {res2.stderr.strip()}")
    return output_jpg


def apply_voice_effect(
    input_wav: Path,
    output_wav: Path,
    pitch_semitones: float = 0.0,
    tempo: float = 1.0,
    effect: str = "none",
) -> Path:
    """Apply instant FFmpeg rubberband pitch/tempo and audio effects to a WAV file."""
    filters = []

    eff_pitch = float(pitch_semitones)
    if effect == "chipmunk" and eff_pitch == 0.0:
        eff_pitch = 6.0
    elif effect == "deep_bass" and eff_pitch == 0.0:
        eff_pitch = -5.0

    eff_tempo = max(0.5, min(2.0, float(tempo)))
    if abs(eff_pitch) > 0.05 or abs(eff_tempo - 1.0) > 0.02:
        pitch_ratio = 2.0 ** (eff_pitch / 12.0)
        filters.append(f"rubberband=pitch={pitch_ratio:.4f}:tempo={eff_tempo:.4f}")

    if effect == "tremolo":
        filters.append("tremolo=f=6.5:d=0.7")
    elif effect == "robot":
        filters.append("tremolo=f=45:d=0.85,highpass=f=250,lowpass=f=3200")
    elif effect == "echo":
        filters.append("aecho=0.8:0.88:60|120:0.4|0.25")
    elif effect == "radio":
        filters.append("highpass=f=350,lowpass=f=3000,acompressor")
    elif effect == "deep_bass":
        filters.append("lowpass=f=2600")

    if not filters:
        filters.append("anull")

    cmd = [
        "ffmpeg",
        "-y",
        "-i", str(input_wav),
        "-af", ",".join(filters),
        "-ar", "24000",
        "-ac", "1",
        "-c:a", "pcm_s16le",
        str(output_wav),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg voice effect failed: {result.stderr.strip()}")
    return output_wav
