
import librosa
import soundfile as sf
import numpy as np


def process_audio(
    input_path,
    output_path,
    start_time=0,
    end_time=None,
    gain=1.0,
    fade_in=0,
    fade_out=0
):
    """Обрезка, изменение громкости и плавные переходы."""

    audio, sample_rate = librosa.load(
        input_path,
        sr=None,
        mono=False
    )

    duration = audio.shape[-1] / sample_rate

    start_time = max(0, float(start_time))

    if end_time is None:
        end_time = duration

    end_time = min(float(end_time), duration)

    if start_time >= end_time:
        raise ValueError("Неверные границы аудиофрагмента.")

    start_sample = int(start_time * sample_rate)
    end_sample = int(end_time * sample_rate)

    audio = audio[..., start_sample:end_sample]

    result_duration = audio.shape[-1] / sample_rate

    if result_duration <= 0:
        raise ValueError("Получен пустой аудиофрагмент.")

    if fade_in < 0 or fade_out < 0:
        raise ValueError("Время затухания не может быть отрицательным.")

    if fade_in + fade_out > result_duration:
        raise ValueError(
            "Суммарная длительность появления и затухания "
            "не должна превышать длину фрагмента."
        )

    audio = audio * float(gain)

    total_samples = audio.shape[-1]

    fade_in_samples = min(
        int(fade_in * sample_rate),
        total_samples
    )

    fade_out_samples = min(
        int(fade_out * sample_rate),
        total_samples
    )

    if fade_in_samples > 0:
        fade = np.linspace(
            0, 1, fade_in_samples, endpoint=True
        )
        audio[..., :fade_in_samples] *= fade

    if fade_out_samples > 0:
        fade = np.linspace(
            1, 0, fade_out_samples, endpoint=True
        )
        audio[..., -fade_out_samples:] *= fade

    audio = np.clip(audio, -1.0, 1.0)

    if audio.ndim == 1:
        sf.write(output_path, audio, sample_rate)
    else:
        sf.write(output_path, audio.T, sample_rate)

    return {
        "output_path": output_path,
        "duration": round(result_duration, 2),
        "sample_rate": sample_rate
    }
