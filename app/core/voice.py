import io
import numpy as np
import soundfile as sf
import librosa
from fastapi import HTTPException


def extract_voice_embedding(audio_bytes: bytes) -> np.ndarray:
    """
    Extract a fixed-length voice embedding using MFCC statistics.
    Accepts WAV/FLAC/OGG if soundfile can decode it.
    """
    try:
        y, sr = sf.read(io.BytesIO(audio_bytes))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid audio file: {e}")

    if y is None or len(y) == 0:
        raise HTTPException(status_code=400, detail="Empty audio")

    # Convert stereo to mono
    if len(y.shape) > 1:
        y = np.mean(y, axis=1)

    # Normalize
    y = y.astype(np.float32)
    max_val = np.max(np.abs(y)) if len(y) else 0.0
    if max_val > 0:
        y = y / max_val

    # Resample to 16k for consistency
    target_sr = 16000
    if sr != target_sr:
        y = librosa.resample(y=y, orig_sr=sr, target_sr=target_sr)
        sr = target_sr

    # Need enough speech
    if len(y) < sr * 1.0:
        raise HTTPException(status_code=400, detail="Audio too short. Record at least 1 second.")

    # MFCC extraction
    mfcc = librosa.feature.mfcc(
        y=y,
        sr=sr,
        n_mfcc=20,
        n_fft=512,
        hop_length=160,
        win_length=400,
        center=True
    )

    # Use mean and std over time to get fixed-length vector
    mfcc_mean = np.mean(mfcc, axis=1)
    mfcc_std = np.std(mfcc, axis=1)

    embedding = np.concatenate([mfcc_mean, mfcc_std]).astype(np.float32)

    norm = np.linalg.norm(embedding)
    if norm == 0:
        raise HTTPException(status_code=400, detail="Could not extract valid voice features")

    return embedding / norm


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    if a.shape != b.shape:
        raise HTTPException(status_code=500, detail="Voice template shape mismatch")

    a_norm = np.linalg.norm(a)
    b_norm = np.linalg.norm(b)
    if a_norm == 0 or b_norm == 0:
        return 0.0

    return float(np.dot(a, b) / (a_norm * b_norm))