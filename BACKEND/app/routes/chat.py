from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.llm_service import generate_response


# Create API router
router = APIRouter()


# Define request structure
class ChatRequest(BaseModel):
    message: str


# Define response structure
class ChatResponse(BaseModel):
    reply: str


# Chat endpoint
@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):

    try:
        answer = await generate_response(request.message)

        return ChatResponse(
            reply=answer
        )

    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=str(e)
        )