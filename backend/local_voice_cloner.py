import json
import os
import shutil
import sys
import uuid
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

import numpy as np

BASE_DIR = Path(__file__).resolve().parent
SEED_VC_DIR = BASE_DIR / "seed_vc"
LOCAL_VOICES_DIR = BASE_DIR / "storage" / "local_voices"
LOCAL_VOICES_DIR.mkdir(parents=True, exist_ok=True)

_SEED_VC_BUNDLE = None


def _get_seed_vc_bundle():
    """Lazily load Seed-VC models once and keep them cached in memory for fast CPU inference."""
    global _SEED_VC_BUNDLE
    if _SEED_VC_BUNDLE is not None:
        return _SEED_VC_BUNDLE

    if str(SEED_VC_DIR) not in sys.path:
        sys.path.insert(0, str(SEED_VC_DIR))

    prev_cwd = os.getcwd()
    try:
        os.chdir(str(SEED_VC_DIR))
        import inference as svc_inf  # type: ignore

        args = SimpleNamespace(
            checkpoint=None,
            config=None,
            f0_condition=False,
            fp16=False,
        )
        _SEED_VC_BUNDLE = (svc_inf.load_models(args), svc_inf)
        return _SEED_VC_BUNDLE
    finally:
        os.chdir(prev_cwd)


def _prepare_clean_speech_wav(input_wav: Path, output_wav: Path, max_seconds: int = 10) -> Path:
    """Strip long silence intervals so reference audio contains clean speech."""
    import librosa
    import soundfile as sf

    y, sr = librosa.load(str(input_wav), sr=24000, mono=True)
    intervals = librosa.effects.split(y, top_db=25)
    if len(intervals) > 0:
        chunks = [y[start:end] for start, end in intervals if (end - start) > int(0.15 * sr)]
        if chunks:
            y = np.concatenate(chunks)
    max_samples = max_seconds * sr
    if len(y) > max_samples:
        y = y[:max_samples]
    sf.write(str(output_wav), y, sr, subtype="PCM_16")
    return output_wav


def analyze_voice_characteristics(wav_path: Path) -> dict:
    """Analyze pitch (F0), vocal range, and speech duration of an uploaded voice clip."""
    import librosa

    y, sr = librosa.load(str(wav_path), sr=24000, mono=True)
    duration = float(len(y) / sr)

    f0 = librosa.yin(y, fmin=65.0, fmax=400.0, sr=sr)
    voiced = f0[(f0 > 70.0) & (f0 < 380.0)]
    median_f0 = float(np.median(voiced)) if len(voiced) > 10 else 150.0
    gender_hint = "male" if median_f0 < 165.0 else "female"

    return {
        "median_f0_hz": round(median_f0, 1),
        "gender_hint": gender_hint,
        "duration_sec": round(duration, 1),
    }


def match_pitch_to_target(source_wav: Path, target_f0_hz: float, out_wav: Path) -> Path:
    """Shift the median pitch (F0) of source_wav to match target_f0_hz."""
    import librosa
    import soundfile as sf

    y, sr = librosa.load(str(source_wav), sr=24000, mono=True)
    f0 = librosa.yin(y, fmin=65.0, fmax=400.0, sr=sr)
    voiced = f0[(f0 > 70.0) & (f0 < 380.0)]
    if len(voiced) > 10 and target_f0_hz > 0:
        src_f0 = float(np.median(voiced))
        n_steps = float(12.0 * np.log2(target_f0_hz / src_f0))
        n_steps = max(-8.0, min(8.0, n_steps))
        if abs(n_steps) >= 0.5:
            y = librosa.effects.pitch_shift(y=y, sr=sr, n_steps=n_steps)
    sf.write(str(out_wav), y, sr, subtype="PCM_16")
    return out_wav


def create_local_cloned_voice(display_name: str, source_wav_path: Path) -> dict:
    """Analyze uploaded audio and save a clean reference clip for Seed-VC exact cloning."""
    voice_id = f"local_{uuid.uuid4().hex[:10]}"
    voice_dir = LOCAL_VOICES_DIR / voice_id
    voice_dir.mkdir(parents=True, exist_ok=True)

    try:
        clean_ref = voice_dir / "reference.wav"
        _prepare_clean_speech_wav(source_wav_path, clean_ref, max_seconds=10)
        analysis = analyze_voice_characteristics(clean_ref)

        meta = {
            "id": voice_id,
            "display_name": display_name.strip() or "My Exact Cloned Voice",
            "type": "local_clone",
            "engine": "seed-vc",
            "analysis": analysis,
            "description": (
                f"Exact Seed-VC clone ({analysis['gender_hint']} ~{analysis['median_f0_hz']} Hz)"
            ),
        }
        (voice_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return meta
    except Exception:
        shutil.rmtree(voice_dir, ignore_errors=True)
        raise


def list_local_voices() -> list[dict]:
    """List all locally saved cloned voices."""
    voices = []
    if not LOCAL_VOICES_DIR.exists():
        return voices
    for meta_file in sorted(
        LOCAL_VOICES_DIR.glob("*/meta.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    ):
        try:
            voices.append(json.loads(meta_file.read_text(encoding="utf-8")))
        except Exception:
            continue
    return voices


def get_local_voice_meta(voice_id: str) -> Optional[dict]:
    meta_file = (LOCAL_VOICES_DIR / voice_id / "meta.json").resolve()
    if not str(meta_file).startswith(str(LOCAL_VOICES_DIR.resolve())) or not meta_file.exists():
        return None
    return json.loads(meta_file.read_text(encoding="utf-8"))


def delete_local_voice(voice_id: str) -> bool:
    """Delete a locally saved cloned voice."""
    voice_dir = (LOCAL_VOICES_DIR / voice_id).resolve()
    if not str(voice_dir).startswith(str(LOCAL_VOICES_DIR.resolve())) or not voice_dir.exists():
        return False
    shutil.rmtree(voice_dir, ignore_errors=True)
    return True


def convert_audio_with_local_voice(
    source_audio_path: Path,
    local_voice_id: str,
    output_wav_path: Path,
    match_f0: bool = True,
    diffusion_steps: int = 8,
) -> Path:
    """Convert source_audio_path to the exact voice of local_voice_id using cached Seed-VC models."""
    import librosa
    import soundfile as sf
    import torch
    import torchaudio

    voice_dir = (LOCAL_VOICES_DIR / local_voice_id).resolve()
    ref_wav = voice_dir / "reference.wav"
    if not ref_wav.exists():
        raise FileNotFoundError(f"Local cloned voice '{local_voice_id}' not found.")

    meta = get_local_voice_meta(local_voice_id) or {}
    target_f0 = (meta.get("analysis") or {}).get("median_f0_hz")

    work_dir = output_wav_path.parent / f"_svc_{uuid.uuid4().hex[:8]}"
    work_dir.mkdir(parents=True, exist_ok=True)
    try:
        src_for_vc = source_audio_path
        if match_f0 and target_f0:
            pitched_src = work_dir / "pitched_src.wav"
            match_pitch_to_target(source_audio_path, float(target_f0), pitched_src)
            src_for_vc = pitched_src

        (models_tuple, svc_inf) = _get_seed_vc_bundle()
        model, semantic_fn, _f0_fn, vocoder_fn, campplus_model, mel_fn, mel_fn_args = models_tuple
        device = svc_inf.device
        sr = mel_fn_args["sampling_rate"]
        hop_length = 256
        max_context_window = sr // hop_length * 30
        overlap_frame_len = 16
        overlap_wave_len = overlap_frame_len * hop_length

        source_audio = librosa.load(str(src_for_vc), sr=sr)[0]
        ref_audio = librosa.load(str(ref_wav), sr=sr)[0]

        source_tensor = torch.tensor(source_audio).unsqueeze(0).float().to(device)
        # Cap reference prompt to 8 seconds for fast DiT attention on CPU
        ref_tensor = torch.tensor(ref_audio[: sr * 8]).unsqueeze(0).float().to(device)

        with torch.no_grad():
            converted_waves_16k = torchaudio.functional.resample(source_tensor, sr, 16000)
        if converted_waves_16k.size(-1) <= 16000 * 30:
            S_alt = semantic_fn(converted_waves_16k)
        else:
            overlapping_time = 5
            S_alt_list = []
            buffer = None
            traversed_time = 0
            while traversed_time < converted_waves_16k.size(-1):
                if buffer is None:
                    chunk = converted_waves_16k[:, traversed_time : traversed_time + 16000 * 30]
                else:
                    chunk = torch.cat(
                        [
                            buffer,
                            converted_waves_16k[
                                :, traversed_time : traversed_time + 16000 * (30 - overlapping_time)
                            ],
                        ],
                        dim=-1,
                    )
                S_alt = semantic_fn(chunk)
                if traversed_time == 0:
                    S_alt_list.append(S_alt)
                else:
                    S_alt_list.append(S_alt[:, 50 * overlapping_time :])
                buffer = chunk[:, -16000 * overlapping_time :]
                traversed_time += (
                    30 * 16000
                    if traversed_time == 0
                    else chunk.size(-1) - 16000 * overlapping_time
                )
            S_alt = torch.cat(S_alt_list, dim=1)

        ori_waves_16k = torchaudio.functional.resample(ref_tensor, sr, 16000)
        S_ori = semantic_fn(ori_waves_16k)

        with torch.no_grad():
            mel = mel_fn(source_tensor)
            mel2 = mel_fn(ref_tensor)

        target_lengths = torch.LongTensor([int(mel.size(2))]).to(mel.device)
        target2_lengths = torch.LongTensor([mel2.size(2)]).to(mel2.device)

        with torch.no_grad():
            feat2 = torchaudio.compliance.kaldi.fbank(
                ori_waves_16k, num_mel_bins=80, dither=0, sample_frequency=16000
            )
            feat2 = feat2 - feat2.mean(dim=0, keepdim=True)
            style2 = campplus_model(feat2.unsqueeze(0))

            cond, _, _, _, _ = model.length_regulator(
                S_alt, ylens=target_lengths, n_quantizers=3, f0=None
            )
            prompt_condition, _, _, _, _ = model.length_regulator(
                S_ori, ylens=target2_lengths, n_quantizers=3, f0=None
            )

        max_source_window = max_context_window - mel2.size(2)
        processed_frames = 0
        generated_wave_chunks = []

        while processed_frames < cond.size(1):
            chunk_cond = cond[:, processed_frames : processed_frames + max_source_window]
            is_last_chunk = processed_frames + max_source_window >= cond.size(1)
            cat_condition = torch.cat([prompt_condition, chunk_cond], dim=1)

            vc_target = model.cfm.inference(
                cat_condition,
                torch.LongTensor([cat_condition.size(1)]).to(mel2.device),
                mel2,
                style2,
                None,
                diffusion_steps,
                inference_cfg_rate=0.7,
            )
            vc_target = vc_target[:, :, mel2.size(-1) :]
            vc_wave = vocoder_fn(vc_target.float()).squeeze()[None, :]

            if processed_frames == 0:
                if is_last_chunk:
                    generated_wave_chunks.append(vc_wave[0].cpu().numpy())
                    break
                generated_wave_chunks.append(vc_wave[0, :-overlap_wave_len].cpu().numpy())
                previous_chunk = vc_wave[0, -overlap_wave_len:]
                processed_frames += vc_target.size(2) - overlap_frame_len
            elif is_last_chunk:
                output_wave = svc_inf.crossfade(
                    previous_chunk.cpu().numpy(), vc_wave[0].cpu().numpy(), overlap_wave_len
                )
                generated_wave_chunks.append(output_wave)
                break
            else:
                output_wave = svc_inf.crossfade(
                    previous_chunk.cpu().numpy(),
                    vc_wave[0, :-overlap_wave_len].cpu().numpy(),
                    overlap_wave_len,
                )
                generated_wave_chunks.append(output_wave)
                previous_chunk = vc_wave[0, -overlap_wave_len:]
                processed_frames += vc_target.size(2) - overlap_frame_len

        final_wave = np.concatenate(generated_wave_chunks)
        sf.write(str(output_wav_path), final_wave, sr, subtype="PCM_16")
        return output_wav_path
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
