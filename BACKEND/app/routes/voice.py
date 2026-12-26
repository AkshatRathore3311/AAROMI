import os
import tempfile

from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel

from app.services.speech_service import speech_service
from app.services.llm_service import generate_response


router = APIRouter()

ALLOWED_EXTENSIONS = {".wav", ".mp3", ".m4a", ".webm"}
MAX_FILE_SIZE = 25 * 1024 * 1024


class VoiceResponse(BaseModel):
    transcript: str
    reply: str


@router.post("/voice/ask", response_model=VoiceResponse)
async def voice_assistant(audio: UploadFile = File(...)):

    suffix = Path(audio.filename or "").suffix.lower()

    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported audio format."
        )

    temp_path = None

    try:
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
                        detail="Audio file exceeds 25 MB."
                    )

                temp_file.write(chunk)

        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Audio file is empty."
            )

        # Step 1: Convert speech into text
        transcript = await run_in_threadpool(
            speech_service.transcribe_audio,
            temp_path
        )

        if not transcript:
            raise HTTPException(
                status_code=400,
                detail="No speech detected in the recording."
            )

        # Step 2: Send recognized text to Gemini
        reply = await generate_response(transcript)

        # Step 3: Return both results
        return VoiceResponse(
            transcript=transcript,
            reply=reply
        )

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"AAROMI processing failed: {str(error)}"
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

        await audio.close()