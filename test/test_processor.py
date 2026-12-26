import numpy as np
import soundfile as sf

from app.audio.processor import process_audio


SR = 44100


def _make_sine(path, duration=3.0, freq=440, amp=0.5):
    t = np.linspace(0, duration, int(SR * duration), endpoint=False)
    signal = amp * np.sin(2 * np.pi * freq * t)
    sf.write(str(path), signal, SR, subtype="PCM_16")


def test_trim_changes_duration(tmp_path):
    src = tmp_path / "src.wav"
    dst = tmp_path / "dst.wav"
    _make_sine(src, duration=3.0)

    result = process_audio(
        input_path=str(src),
        output_path=str(dst),
        start_time=0.5,
        end_time=1.5,
        gain=1.0,
        fade_in=0.0,
        fade_out=0.0
    )

    assert dst.exists()
    assert abs(result["duration"] - 1.0) < 0.05


def test_gain_scales_amplitude(tmp_path):
    src = tmp_path / "src.wav"
    dst = tmp_path / "dst.wav"
    _make_sine(src, duration=1.0, amp=0.5)

    process_audio(
        input_path=str(src),
        output_path=str(dst),
        start_time=0.0,
        end_time=1.0,
        gain=0.5,
        fade_in=0.0,
        fade_out=0.0
    )

    data, _ = sf.read(str(dst))
    assert np.max(np.abs(data)) < 0.35


def test_fade_in_out(tmp_path):
    src = tmp_path / "src.wav"
    dst = tmp_path / "dst.wav"
    _make_sine(src, duration=2.0, amp=0.5)

    process_audio(
        input_path=str(src),
        output_path=str(dst),
        start_time=0.0,
        end_time=2.0,
        gain=1.0,
        fade_in=0.5,
        fade_out=0.5
    )

    data, sr = sf.read(str(dst))

    head = data[:int(0.1 * sr)]
    middle = data[int(0.5 * sr):int(1.5 * sr)]
    tail = data[-int(0.1 * sr):]

    head_max = np.max(np.abs(head))
    middle_max = np.max(np.abs(middle))
    tail_max = np.max(np.abs(tail))

    assert head_max < middle_max * 0.5
    assert tail_max < middle_max * 0.5


def test_invalid_bounds_raise(tmp_path):
    src = tmp_path / "src.wav"
    dst = tmp_path / "dst.wav"
    _make_sine(src, duration=2.0)

    try:
        process_audio(
            input_path=str(src),
            output_path=str(dst),
            start_time=1.5,
            end_time=1.0
        )
        assert False, "Ожидалось ValueError"
    except ValueError:
        pass