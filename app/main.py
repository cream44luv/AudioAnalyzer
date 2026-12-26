from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from pydantic import BaseModel

from app.audio.analyzer import analyze_audio
from app.audio.processor import process_audio


BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
RESULT_DIR = BASE_DIR / "results"

UPLOAD_DIR.mkdir(exist_ok=True)
RESULT_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {".mp3", ".wav", ".flac", ".ogg", ".m4a"}

app = FastAPI(
    title="AudioAnalyzer",
    description="Система анализа и обработки аудиотреков",
    version="1.0.0"
)

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "app" / "static"),
    name="static"
)

templates = Jinja2Templates(
    directory=BASE_DIR / "app" / "templates"
)


class ProcessingSettings(BaseModel):
    start_time: float = 0
    end_time: float | None = None
    gain: float = 1.0
    fade_in: float = 0
    fade_out: float = 0


@app.get("/")
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={}
    )


@app.post("/api/upload")
async def upload_audio(file: UploadFile = File(...)):
    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Неподдерживаемый формат аудио."
        )

    file_id = str(uuid4())
    file_path = UPLOAD_DIR / f"{file_id}{extension}"

    try:
        content = await file.read()

        if not content:
            raise HTTPException(
                status_code=400,
                detail="Загружен пустой файл."
            )

        file_path.write_bytes(content)

    finally:
        await file.close()

    return {
        "file_id": file_id,
        "filename": file.filename,
        "message": "Файл успешно загружен."
    }


@app.get("/api/audio/{file_id}")
async def get_audio(file_id: str):
    matches = list(UPLOAD_DIR.glob(f"{file_id}.*"))

    if not matches:
        raise HTTPException(
            status_code=404,
            detail="Аудиофайл не найден."
        )

    return FileResponse(matches[0])


@app.get("/api/analyze/{file_id}")
async def analyze(file_id: str):
    matches = list(UPLOAD_DIR.glob(f"{file_id}.*"))

    if not matches:
        raise HTTPException(
            status_code=404,
            detail="Аудиофайл не найден."
        )

    try:
        result = analyze_audio(str(matches[0]))
        result["filename"] = matches[0].name
        return result

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка анализа аудио: {str(error)}"
        )


@app.post("/api/process/{file_id}")
async def process(file_id: str, settings: ProcessingSettings):
    matches = list(UPLOAD_DIR.glob(f"{file_id}.*"))

    if not matches:
        raise HTTPException(
            status_code=404,
            detail="Исходный аудиофайл не найден."
        )

    if (
        settings.start_time < 0
        or settings.gain < 0
        or settings.fade_in < 0
        or settings.fade_out < 0
    ):
        raise HTTPException(
            status_code=400,
            detail="Параметры обработки не могут быть отрицательными."
        )

    output_name = f"{file_id}_processed.wav"
    output_path = RESULT_DIR / output_name

    try:
        result = process_audio(
            input_path=str(matches[0]),
            output_path=str(output_path),
            start_time=settings.start_time,
            end_time=settings.end_time,
            gain=settings.gain,
            fade_in=settings.fade_in,
            fade_out=settings.fade_out
        )

        return {
            "message": "Обработка завершена.",
            "download_url": f"/api/download/{output_name}",
            "duration": result["duration"],
            "sample_rate": result["sample_rate"]
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка обработки: {str(error)}"
        )


@app.get("/api/download/{filename}")
async def download_result(filename: str):
    if Path(filename).name != filename:
        raise HTTPException(
            status_code=400,
            detail="Некорректное имя файла."
        )

    if not filename.endswith("_processed.wav"):
        raise HTTPException(
            status_code=400,
            detail="Недопустимый формат результата."
        )

    file_path = RESULT_DIR / filename

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Результат не найден."
        )

    return FileResponse(
        path=file_path,
        media_type="audio/wav",
        filename=filename
    )