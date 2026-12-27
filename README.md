<div align="center">

# 🎧 AudioAnalyzer

**Автоматизированная информационная система анализа и обработки аудиотреков**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![librosa](https://img.shields.io/badge/librosa-audio%20analysis-orange?style=for-the-badge)](https://librosa.org/)
[![pytest](https://img.shields.io/badge/pytest-8%20passed-brightgreen?style=for-the-badge&logo=pytest&logoColor=white)](https://pytest.org/)
[![License](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](LICENSE)

Учебный проект в рамках научно-исследовательской работы (НИР)  
Самарский национальный исследовательский университет имени академика С.П. Королёва  
Институт информатики и кибернетики · Кафедра информационных систем и технологий

</div>

---

## 📖 О проекте

**AudioAnalyzer** — веб-приложение для автоматического анализа и редактирования аудиотреков.  
Система принимает аудиофайл, извлекает ключевые характеристики (темп, тональность, громкость, наличие вокала), формирует сводный **вердикт** по треку и позволяет отредактировать аудиодорожку с экспортом результата в WAV.

### Возможности

- 🎵 Загрузка аудио: **MP3, WAV, FLAC, OGG, M4A**
- 📊 Автоматический анализ:
  - темп (**BPM**);
  - тональность (**major / minor**) по chroma-признакам и профилям Крумхансля–Шмуклера;
  - средняя громкость (**RMS**) и пиковый уровень (**Peak**);
  - интегрированная громкость по стандарту **ITU-R BS.1770 (LUFS)**;
  - эвристическое обнаружение вокала (**VAD** по энергии в полосе 300–3400 Гц и spectral flatness);
  - сводный **вердикт** (клиппинг, тихо/громко, вероятное наличие вокала).
- 🌊 Визуализация формы волны на Canvas с маркерами обрезки.
- ✂️ Редактор аудиодорожки:
  - обрезка фрагмента (**trim**);
  - изменение усиления (**gain**);
  - плавное появление и затухание (**fade in / fade out**);
  - предпрослушивание с live-эффектами через **Web Audio API**;
  - экспорт результата в **WAV**.
- 🌑 Адаптивный тёмный интерфейс.

---

## 🖼 Скриншоты

> Скриншоты лежат в папке `docs/`.

![Главная страница](docs/screenshot-main.png)

![Анализ и вердикт](docs/screenshot-analysis.png)

![Редактор аудиодорожки](docs/screenshot-editor.png)

---

## 🧱 Стек технологий

| Слой | Технологии |
|------|------------|
| Backend | Python 3.12, FastAPI, Uvicorn, Jinja2, python-multipart |
| Аудио и DSP | librosa, soundfile, numpy, scipy, pyloudnorm |
| Frontend | HTML5, CSS3, JavaScript (Vanilla), Canvas API, Web Audio API |
| Тестирование | pytest |

---

## 🏗 Архитектура

```mermaid
flowchart LR
    Client["Клиент<br/>HTML / CSS / JS<br/>Canvas + Web Audio"] -->|HTTP REST| API["FastAPI<br/>app/main.py"]
    API -->|анализ| Analyzer["analyzer.py<br/>BPM · Key · LUFS · VAD · Вердикт"]
    API -->|обработка| Processor["processor.py<br/>trim · gain · fade"]
    API -->|сохранение| Uploads[("uploads/")]
    Processor -->|экспорт| Results[("results/")]