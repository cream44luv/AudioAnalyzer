import numpy as np
import soundfile as sf

from app.audio.analyzer import analyze_audio


SR = 44100


def _write_wav(path, data, sr=SR, subtype="PCM_16"):
    sf.write(str(path), data, sr, subtype=subtype)


def test_sine_440(tmp_path):
    t = np.linspace(0, 2.0, int(SR * 2.0), endpoint=False)
    signal = 0.5 * np.sin(2 * np.pi * 440 * t)

    path = tmp_path / "sine_440.wav"
    _write_wav(path, signal)

    result = analyze_audio(str(path))

    assert abs(result["duration"] - 2.0) < 0.05
    assert result["sample_rate"] == SR
    assert result["peak_volume"] <= 1.0
    assert result["average_volume"] > 0.0
    assert result["lufs"] is not None
    assert result["key"] in [n + " major" for n in
                             ["C", "C#", "D", "D#", "E", "F",
                              "F#", "G", "G#", "A", "A#", "B"]] + \
                            [n + " minor" for n in
                             ["C", "C#", "D", "D#", "E", "F",
                              "F#", "G", "G#", "A", "A#", "B"]]
    assert isinstance(result["verdict"], list)
    assert len(result["verdict"]) >= 1
    assert len(result["waveform"]) > 0


def test_click_track_120_bpm(tmp_path):
    duration = 10.0
    n_samples = int(SR * duration)
    signal = np.zeros(n_samples)

    # Клик каждые 0.5 с = 120 BPM
    click = np.zeros(int(SR * 0.02))
    click[:200] = 1.0

    for i in range(int(duration / 0.5)):
        start = int(i * 0.5 * SR)
        end = start + len(click)
        if end <= n_samples:
            signal[start:end] += click

    path = tmp_path / "click_120.wav"
    _write_wav(path, signal)

    result = analyze_audio(str(path))

    assert 115.0 <= result["tempo"] <= 125.0, f"BPM={result['tempo']}"
    assert result["peak_volume"] > 0.1
    assert result["has_vocals"] is False


def test_white_noise(tmp_path):
    rng = np.random.default_rng(42)
    signal = rng.normal(0, 0.2, int(SR * 3.0))
    signal = np.clip(signal, -0.9, 0.9)

    path = tmp_path / "white_noise.wav"
    _write_wav(path, signal)

    result = analyze_audio(str(path))

    assert result["peak_volume"] < 0.99
    assert result["has_vocals"] is False
    assert result["lufs"] is not None
    assert not any("клиппинг" in item.lower() for item in result["verdict"])


def test_clipping_detected(tmp_path):
    t = np.linspace(0, 1.0, SR, endpoint=False)
    signal = 1.2 * np.sin(2 * np.pi * 440 * t)

    path = tmp_path / "clipping.wav"
    _write_wav(path, signal, subtype="FLOAT")

    result = analyze_audio(str(path))

    assert result["peak_volume"] >= 0.99
    assert any("клиппинг" in item.lower() for item in result["verdict"])