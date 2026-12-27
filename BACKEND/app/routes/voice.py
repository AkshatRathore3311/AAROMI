import os
import uuid
import tempfile

from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool
from starlette.background import BackgroundTask

from app.services.speech_service import speech_service
from app.services.llm_service import generate_response
from app.services.tts_service import tts_service


router = APIRouter()

# Backend directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Voice reference recording
SPEAKER_WAV = BASE_DIR / "test_audio.wav"

# Generated audio directory
AUDIO_DIR = BASE_DIR / "generated_audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".wav", ".mp3", ".m4a", ".webm"}

MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB


class VoiceResponse(BaseModel):
    transcript: str
    reply: str
    audio_url: str


@router.post("/voice/ask", response_model=VoiceResponse)
async def voice_assistant(audio: UploadFile = File(...)):

    suffix = Path(audio.filename or "").suffix.lower()

    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported audio format."
        )

    if not SPEAKER_WAV.is_file():
        raise HTTPException(
            status_code=500,
            detail=f"Voice reference recording not found: {SPEAKER_WAV.name}"
        )

    temp_path = None

    try:

        # Save uploaded microphone audio temporarily
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix
        ) as temp_file:

            temp_path = temp_file.name
            total_size = 0

            while True:

                chunk = await audio.read(1024 * 1024)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="Audio file exceeds the 25 MB limit."
                    )

                temp_file.write(chunk)

        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded audio file is empty."
            )

        # Step 1: Speech-to-Text
        transcript = await run_in_threadpool(
            speech_service.transcribe_audio,
            temp_path
        )

        if not transcript:
            raise HTTPException(
                status_code=400,
                detail="No speech detected."
            )

        # Step 2: Gemini response generation
        reply = await generate_response(transcript)

        if not reply:
            raise HTTPException(
                status_code=502,
                detail="Gemini returned an empty response."
            )

        # Step 3: Generate unique audio filename
        audio_filename = f"{uuid.uuid4().hex}.wav"

        audio_path = AUDIO_DIR / audio_filename

        # Step 4: Text-to-Speech
        await run_in_threadpool(
            tts_service.generate_speech,
            reply,
            str(SPEAKER_WAV),
            str(audio_path),
            "en"
        )

        if not audio_path.is_file():
            raise RuntimeError("TTS audio file was not generated.")

        # Step 5: Return transcript, reply and audio URL
        return VoiceResponse(
            transcript=transcript,
            reply=reply,
            audio_url=f"/api/v1/voice/audio/{audio_filename}"
        )

    except HTTPException:
        raise

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"AROMA processing failed: {str(error)}"
        ) from error

    finally:

        # Remove temporary microphone recording
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

        await audio.close()


@router.get("/voice/audio/{filename}")
async def get_generated_audio(filename: str):

    # Only allow generated WAV files
    if Path(filename).name != filename or not filename.endswith(".wav"):
        raise HTTPException(
            status_code=400,
            detail="Invalid audio filename."
        )

    audio_path = AUDIO_DIR / filename

    if not audio_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Generated audio file not found."
        )

    return FileResponse(
        path=audio_path,
        media_type="audio/wav",
        filename=filename,
        background=BackgroundTask(os.remove, audio_path)
    )