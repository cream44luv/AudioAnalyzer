
let currentFileId = null;
let trackDuration = 0;
let audio = new Audio();
let audioContext = null;
let gainNode = null;
let sourceNode = null;
let waveformData = [];

let startTime = 0;
let endTime = 0;
let isDragging = null;

const $ = (id) => document.getElementById(id);

const canvas = $("waveform");
const ctx = canvas.getContext("2d");

const startSlider = $("startSlider");
const endSlider = $("endSlider");
const fadeInSlider = $("fadeInSlider");
const fadeOutSlider = $("fadeOutSlider");
const volumeSlider = $("volumeSlider");


function formatTime(seconds) {
    if (!Number.isFinite(seconds)) return "00:00";

    const minutes = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);

    return String(minutes).padStart(2, "0") + ":" +
           String(secs).padStart(2, "0");
}


function showMessage(id, message) {
    $(id).textContent = message;
}


function getGain() {
    return Number(volumeSlider.value) / 100;
}


function getFadeIn() {
    return Number(fadeInSlider.value);
}


function getFadeOut() {
    return Number(fadeOutSlider.value);
}


function updateValues() {
    $("startValue").textContent = startTime.toFixed(1) + " сек.";
    $("endValue").textContent = endTime.toFixed(1) + " сек.";

    $("fadeInValue").textContent = getFadeIn().toFixed(1) + " сек.";
    $("fadeOutValue").textContent = getFadeOut().toFixed(1) + " сек.";

    $("volumeValue").textContent = volumeSlider.value + "%";

    $("selectionStartLabel").textContent = formatTime(startTime);
    $("selectionEndLabel").textContent = formatTime(endTime);

    $("trackDuration").textContent = formatTime(trackDuration);
}


function initializeAudioContext() {
    if (audioContext) return;

    audioContext = new (window.AudioContext ||
                        window.webkitAudioContext)();

    sourceNode = audioContext.createMediaElementSource(audio);

    gainNode = audioContext.createGain();

    sourceNode.connect(gainNode);
    gainNode.connect(audioContext.destination);
}


function updateLiveGain() {
    if (!gainNode || !trackDuration) return;

    const current = audio.currentTime;
    const selectedDuration = endTime - startTime;

    let fade = 1;

    if (getFadeIn() > 0) {
        fade = Math.min(fade, (current - startTime) / getFadeIn());
    }

    if (getFadeOut() > 0) {
        fade = Math.min(
            fade,
            (endTime - current) / getFadeOut()
        );
    }

    fade = Math.max(0, Math.min(1, fade));

    const targetGain = getGain() * fade;

    gainNode.gain.setTargetAtTime(
        targetGain,
        audioContext.currentTime,
        0.015
    );
}


function setSelection(start, end, seek = true) {
    if (!trackDuration) return;

    const minLength = Math.min(0.1, trackDuration);

    startTime = Math.max(
        0,
        Math.min(start, trackDuration - minLength)
    );

    endTime = Math.max(
        startTime + minLength,
        Math.min(end, trackDuration)
    );

    startSlider.value = startTime;
    endSlider.value = endTime;

    const selectedDuration = endTime - startTime;

    fadeInSlider.max = Math.min(10, selectedDuration);
    fadeOutSlider.max = Math.min(10, selectedDuration);

    if (getFadeIn() > selectedDuration) {
        fadeInSlider.value = selectedDuration;
    }

    if (getFadeOut() > selectedDuration) {
        fadeOutSlider.value = selectedDuration;
    }

    if (seek && audio.currentTime < startTime) {
        audio.currentTime = startTime;
    }

    if (seek && audio.currentTime > endTime) {
        audio.currentTime = startTime;
    }

    updateValues();
    drawWaveform();
    updateLiveGain();
}


function drawWaveform() {
    const width = canvas.width;
    const height = canvas.height;

    ctx.clearRect(0, 0, width, height);

    ctx.fillStyle = "#090c0a";
    ctx.fillRect(0, 0, width, height);

    if (!waveformData.length || !trackDuration) {
        ctx.fillStyle = "#6b756d";
        ctx.font = "14px Segoe UI";
        ctx.textAlign = "center";
        ctx.fillText(
            "Загрузите аудиофайл для отображения волны",
            width / 2,
            height / 2
        );
        return;
    }

    const startX = startTime / trackDuration * width;
    const endX = endTime / trackDuration * width;

    // Фон невыбранных участков
    ctx.fillStyle = "#171c18";
    ctx.fillRect(0, 0, width, height);

    // Выбранный фрагмент
    ctx.fillStyle = "#182619";
    ctx.fillRect(startX, 0, endX - startX, height);

    const center = height / 2;
    const step = width / waveformData.length;

    for (let i = 0; i < waveformData.length; i++) {
        const x = i * step;
        const value = waveformData[i];

        const selected = x >= startX && x <= endX;

        ctx.fillStyle = selected ? "#b6ff36" : "#505b51";

        const barHeight = Math.max(2, value * height * 0.8);

        ctx.fillRect(
            x,
            center - barHeight / 2,
            Math.max(1, step - 1),
            barHeight
        );
    }

    // Вертикальные маркеры
    ctx.fillStyle = "#b6ff36";
    ctx.fillRect(startX - 2, 0, 3, height);
    ctx.fillRect(endX - 2, 0, 3, height);

    // Маркеры-указатели
    ctx.beginPath();
    ctx.moveTo(startX - 7, 0);
    ctx.lineTo(startX + 7, 0);
    ctx.lineTo(startX, 10);
    ctx.fill();

    ctx.beginPath();
    ctx.moveTo(endX - 7, 0);
    ctx.lineTo(endX + 7, 0);
    ctx.lineTo(endX, 10);
    ctx.fill();

    // Позиция воспроизведения
    const playX = audio.currentTime / trackDuration * width;

    ctx.fillStyle = "#ffffff";
    ctx.fillRect(playX, 0, 1.5, height);
}


function drawPlayhead() {
    if (!trackDuration) return;

    const current = audio.currentTime;
    const x = current / trackDuration * canvas.width;

    drawWaveform();

    ctx.fillStyle = "#ffffff";
    ctx.fillRect(x, 0, 2, canvas.height);

    $("currentTimeLabel").textContent = formatTime(current);
    $("timeCurrent").textContent = formatTime(current);
}


function loadWaveform(values) {
    waveformData = values || [];
    drawWaveform();
}


async function loadAndAnalyze(file) {
    const formData = new FormData();
    formData.append("file", file);

    $("uploadButton").disabled = true;
    showMessage("status", "Загружаем аудиофайл...");

    try {
        const uploadResponse = await fetch("/api/upload", {
            method: "POST",
            body: formData
        });

        const uploadData = await uploadResponse.json();

        if (!uploadResponse.ok) {
            throw new Error(uploadData.detail || "Ошибка загрузки");
        }

        currentFileId = uploadData.file_id;

        showMessage("status", "Файл загружен. Анализируем...");

        const analysisResponse = await fetch(
            `/api/analyze/${currentFileId}`
        );

        const analysis = await analysisResponse.json();

        if (!analysisResponse.ok) {
            throw new Error(analysis.detail || "Ошибка анализа");
        }

        // Загружаем исходный трек
        audio.pause();
        audio.src = `/api/audio/${currentFileId}`;
        audio.load();

        audio.addEventListener("loadedmetadata", function onLoaded() {
            audio.removeEventListener("loadedmetadata", onLoaded);

            trackDuration = audio.duration;

            $("trackTitle").textContent = file.name;
            $("trackDescription").textContent =
                `${formatTime(trackDuration)} · ${analysis.sample_rate} Hz`;

            $("timeTotal").textContent = formatTime(trackDuration);

            startSlider.max = trackDuration;
            endSlider.max = trackDuration;

            setSelection(0, trackDuration, false);
        });

        initializeAudioContext();

        loadWaveform(analysis.waveform);

        $("tempo").textContent = analysis.tempo;
        $("key").textContent = analysis.key;
        $("duration").textContent = analysis.duration;
        $("sampleRate").textContent = analysis.sample_rate;
        $("averageVolume").textContent = analysis.average_volume;
        $("peakVolume").textContent = analysis.peak_volume;

        showMessage("status", "Анализ успешно завершён.");

    } catch (error) {
        showMessage("status", "Ошибка: " + error.message);
    } finally {
        $("uploadButton").disabled = false;
    }
}


$("audioFile").addEventListener("change", () => {
    const file = $("audioFile").files[0];

    $("fileName").textContent =
        file ? file.name : "Перетащите файл или нажмите здесь";
});


$("uploadButton").addEventListener("click", async () => {
    const file = $("audioFile").files[0];

    if (!file) {
        showMessage("status", "Сначала выберите аудиофайл.");
        return;
    }

    await loadAndAnalyze(file);
});


$("playButton").addEventListener("click", async () => {
    if (!currentFileId) {
        showMessage("status", "Сначала загрузите аудиофайл.");
        return;
    }

    initializeAudioContext();

    if (audioContext.state === "suspended") {
        await audioContext.resume();
    }

    if (
        audio.currentTime < startTime ||
        audio.currentTime >= endTime
    ) {
        audio.currentTime = startTime;
    }

    await audio.play();

    $("playButton").textContent = "Ⅱ";
    $("playbackState").textContent = "PLAYING";
});


$("stopButton").addEventListener("click", () => {
    audio.pause();

    if (currentFileId) {
        audio.currentTime = startTime;
    }

    $("playButton").textContent = "▶";
    $("playbackState").textContent = "STOPPED";

    drawPlayhead();
});


audio.addEventListener("timeupdate", () => {
    if (audio.currentTime >= endTime && !audio.paused) {
        audio.pause();
        audio.currentTime = startTime;

        $("playButton").textContent = "▶";
        $("playbackState").textContent = "STOPPED";
    }

    updateLiveGain();
    drawPlayhead();
});


audio.addEventListener("ended", () => {
    $("playButton").textContent = "▶";
    $("playbackState").textContent = "STOPPED";
});


audio.addEventListener("pause", () => {
    if (audio.currentTime >= endTime) {
        audio.currentTime = startTime;
    }

    $("playButton").textContent = "▶";
    $("playbackState").textContent = "STOPPED";
});


startSlider.addEventListener("input", () => {
    const value = Number(startSlider.value);

    setSelection(
        Math.min(value, endTime - 0.1),
        endTime
    );
});


endSlider.addEventListener("input", () => {
    const value = Number(endSlider.value);

    setSelection(
        startTime,
        Math.max(value, startTime + 0.1)
    );
});


fadeInSlider.addEventListener("input", () => {
    updateValues();
    updateLiveGain();
});


fadeOutSlider.addEventListener("input", () => {
    updateValues();
    updateLiveGain();
});


volumeSlider.addEventListener("input", () => {
    updateValues();
    updateLiveGain();
});


canvas.addEventListener("pointerdown", (event) => {
    if (!trackDuration) return;

    const rect = canvas.getBoundingClientRect();
    const x = (event.clientX - rect.left) / rect.width;
    const time = Math.max(0, Math.min(1, x)) * trackDuration;

    const startDistance = Math.abs(time - startTime);
    const endDistance = Math.abs(time - endTime);

    isDragging = startDistance <= endDistance ? "start" : "end";

    canvas.setPointerCapture(event.pointerId);
    moveWaveMarker(event);
});


canvas.addEventListener("pointermove", (event) => {
    if (!isDragging) return;
    moveWaveMarker(event);
});


canvas.addEventListener("pointerup", () => {
    isDragging = null;
});


canvas.addEventListener("pointercancel", () => {
    isDragging = null;
});


function moveWaveMarker(event) {
    const rect = canvas.getBoundingClientRect();
    const x = (event.clientX - rect.left) / rect.width;
    const time = Math.max(0, Math.min(1, x)) * trackDuration;

    if (isDragging === "start") {
        setSelection(
            Math.min(time, endTime - 0.1),
            endTime
        );
    } else {
        setSelection(
            startTime,
            Math.max(time, startTime + 0.1)
        );
    }
}


$("resetButton").addEventListener("click", () => {
    if (!currentFileId) return;

    audio.pause();

    fadeInSlider.value = 0;
    fadeOutSlider.value = 0;
    volumeSlider.value = 100;

    setSelection(0, trackDuration);

    $("playButton").textContent = "▶";
    $("playbackState").textContent = "STOPPED";

    updateValues();
    showMessage("processStatus", "Настройки сброшены.");
});


$("processButton").addEventListener("click", async () => {
    if (!currentFileId) {
        showMessage("processStatus", "Сначала загрузите аудиофайл.");
        return;
    }

    const settings = {
        start_time: startTime,
        end_time: endTime,
        gain: getGain(),
        fade_in: getFadeIn(),
        fade_out: getFadeOut()
    };

    audio.pause();

    $("processButton").disabled = true;
    $("downloadLink").hidden = true;

    showMessage("processStatus", "Обрабатываем аудиофайл...");

    try {
        const response = await fetch(
            `/api/process/${currentFileId}`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(settings)
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Ошибка обработки");
        }

        $("downloadLink").href = data.download_url;
        $("downloadLink").hidden = false;

        showMessage(
            "processStatus",
            `Готово. Длительность: ${data.duration} сек.`
        );

    } catch (error) {
        showMessage("processStatus", "Ошибка: " + error.message);
    } finally {
        $("processButton").disabled = false;
    }
});


$("separateButton").addEventListener("click", async () => {
    if (!currentFileId) {
        showMessage("separationStatus", "Сначала загрузите аудиофайл.");
        return;
    }

    const button = $("separateButton");
    button.disabled = true;

    $("instrumentalPlayer").hidden = true;

    showMessage(
        "separationStatus",
        "Выполняется разделение вокала и инструментальной части. Это может занять несколько минут..."
    );

    try {
        const response = await fetch(
            `/api/separate/${currentFileId}`,
            { method: "POST" }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Ошибка разделения");
        }

        $("instrumentalPlayer").src = data.download_url;
        $("instrumentalPlayer").hidden = false;

        showMessage(
            "separationStatus",
            "Инструментальная версия готова. Теперь можно её прослушать."
        );

    } catch (error) {
        showMessage("separationStatus", "Ошибка: " + error.message);
    } finally {
        button.disabled = false;
    }
});


window.addEventListener("resize", () => {
    drawWaveform();
});

drawWaveform();
updateValues();
