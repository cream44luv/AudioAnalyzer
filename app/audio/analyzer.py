import librosa
import numpy as np

try:
    import pyloudnorm as pyln
except ImportError:
    pyln = None


NOTES = [
    "C", "C#", "D", "D#", "E", "F",
    "F#", "G", "G#", "A", "A#", "B"
]

MAJOR_PROFILE = np.array([
    6.35, 2.23, 3.48, 2.33, 4.38, 4.09,
    2.52, 5.19, 2.39, 3.66, 2.29, 2.88
])

MINOR_PROFILE = np.array([
    6.33, 2.68, 3.52, 5.38, 2.60, 3.53,
    2.54, 4.75, 3.98, 2.69, 3.34, 3.17
])


def _estimate_lufs(audio, sample_rate):
    if pyln is None:
        return None
    try:
        meter = pyln.Meter(sample_rate)
        value = float(meter.integrated_loudness(audio))
        if not np.isfinite(value):
            return None
        return round(value, 2)
    except Exception:
        return None


def _estimate_vocal(audio, sample_rate):
    S = np.abs(librosa.stft(audio, n_fft=2048, hop_length=512))
    power = S ** 2

    freqs = librosa.fft_frequencies(sr=sample_rate, n_fft=2048)
    vocal_mask = (freqs >= 300) & (freqs <= 3400)

    if vocal_mask.any():
        vocal_energy = float(np.sum(power[vocal_mask]))
    else:
        vocal_energy = 0.0

    total_energy = float(np.sum(power)) + 1e-12
    vocal_ratio = vocal_energy / total_energy

    flatness = float(np.mean(librosa.feature.spectral_flatness(S=S)))

    has_vocals = bool(
        vocal_ratio > 0.40
        and 0.01 < flatness < 0.65
    )

    return {
        "has_vocals": has_vocals,
        "vocal_ratio": round(vocal_ratio, 4),
        "spectral_flatness": round(flatness, 4)
    }


def _build_verdict(peak_volume, lufs, has_vocals):
    verdict = []

    if peak_volume >= 0.99:
        verdict.append("Обнаружена перегрузка/клиппинг (пик ≥ 0.99).")

    if lufs is not None:
        if lufs < -18:
            verdict.append("Трек слишком тихий (LUFS < -18).")
        elif lufs > -9:
            verdict.append("Трек слишком громкий (LUFS > -9).")

    if has_vocals:
        verdict.append("Вероятно, присутствует вокал (эвристика VAD).")

    if not verdict:
        verdict.append("Существенных проблем не выявлено.")

    return verdict


def analyze_audio(file_path):
    """Анализирует аудиофайл и возвращает его основные характеристики."""

    audio, sample_rate = librosa.load(
        file_path,
        sr=None,
        mono=True
    )

    duration = librosa.get_duration(
        y=audio,
        sr=sample_rate
    )

    # Темп
    tempo, _ = librosa.beat.beat_track(
        y=audio,
        sr=sample_rate
    )

    tempo_value = float(np.asarray(tempo).reshape(-1)[0])

    # Тональность по chroma-признакам
    chroma = librosa.feature.chroma_stft(
        y=audio,
        sr=sample_rate
    )

    chroma_mean = np.mean(chroma, axis=1)

    major_scores = []
    minor_scores = []

    for shift in range(12):
        shifted = np.roll(chroma_mean, -shift)
        major_scores.append(np.corrcoef(shifted, MAJOR_PROFILE)[0, 1])
        minor_scores.append(np.corrcoef(shifted, MINOR_PROFILE)[0, 1])

    major_scores = np.nan_to_num(major_scores)
    minor_scores = np.nan_to_num(minor_scores)

    if np.max(major_scores) >= np.max(minor_scores):
        key_index = int(np.argmax(major_scores))
        key = NOTES[key_index] + " major"
        key_confidence = float(np.max(major_scores))
    else:
        key_index = int(np.argmax(minor_scores))
        key = NOTES[key_index] + " minor"
        key_confidence = float(np.max(minor_scores))

    # Громкость
    rms = librosa.feature.rms(y=audio)[0]
    average_volume = float(np.mean(rms))
    peak_volume = float(np.max(np.abs(audio)))

    # LUFS
    lufs = _estimate_lufs(audio, sample_rate)

    # Детектор вокала
    vocal = _estimate_vocal(audio, sample_rate)

    # Вердикт
    verdict = _build_verdict(peak_volume, lufs, vocal["has_vocals"])

    # Волна для браузера
    waveform = audio[::max(1, len(audio) // 500)].tolist()
    waveform = [float(value) for value in waveform[:500]]

    return {
        "duration": round(float(duration), 2),
        "sample_rate": int(sample_rate),
        "tempo": round(tempo_value, 2),
        "key": key,
        "key_confidence": round(key_confidence, 4),
        "average_volume": round(average_volume, 4),
        "peak_volume": round(peak_volume, 4),
        "lufs": lufs,
        "has_vocals": vocal["has_vocals"],
        "vocal_ratio": vocal["vocal_ratio"],
        "spectral_flatness": vocal["spectral_flatness"],
        "verdict": verdict,
        "waveform": waveform
    }