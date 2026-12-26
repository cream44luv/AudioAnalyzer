
import librosa
import numpy as np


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

    # Определение темпа
    tempo, beat_frames = librosa.beat.beat_track(
        y=audio,
        sr=sample_rate
    )

    tempo_value = float(np.asarray(tempo).reshape(-1)[0])

    # Анализ тональности по chroma-признакам
    chroma = librosa.feature.chroma_stft(
        y=audio,
        sr=sample_rate
    )

    chroma_mean = np.mean(chroma, axis=1)

    notes = [
        "C", "C#", "D", "D#", "E", "F",
        "F#", "G", "G#", "A", "A#", "B"
    ]

    major_profile = np.array([
        6.35, 2.23, 3.48, 2.33, 4.38, 4.09,
        2.52, 5.19, 2.39, 3.66, 2.29, 2.88
    ])

    minor_profile = np.array([
        6.33, 2.68, 3.52, 5.38, 2.60, 3.53,
        2.54, 4.75, 3.98, 2.69, 3.34, 3.17
    ])

    major_scores = []
    minor_scores = []

    for shift in range(12):
        shifted = np.roll(chroma_mean, -shift)
        major_scores.append(np.corrcoef(shifted, major_profile)[0, 1])
        minor_scores.append(np.corrcoef(shifted, minor_profile)[0, 1])

    major_scores = np.nan_to_num(major_scores)
    minor_scores = np.nan_to_num(minor_scores)

    if np.max(major_scores) >= np.max(minor_scores):
        key_index = int(np.argmax(major_scores))
        key = notes[key_index] + " major"
    else:
        key_index = int(np.argmax(minor_scores))
        key = notes[key_index] + " minor"

    # Громкость
    rms = librosa.feature.rms(y=audio)[0]
    average_volume = float(np.mean(rms))
    peak_volume = float(np.max(np.abs(audio)))

    # Форма волны для отображения в браузере
    waveform = audio[::max(1, len(audio) // 500)].tolist()
    waveform = [float(value) for value in waveform[:500]]

    return {
        "duration": round(float(duration), 2),
        "sample_rate": int(sample_rate),
        "tempo": round(tempo_value, 2),
        "key": key,
        "average_volume": round(average_volume, 4),
        "peak_volume": round(peak_volume, 4),
        "waveform": waveform
    }
