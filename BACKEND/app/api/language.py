"""Language and translation API routes."""

from fastapi import APIRouter, HTTPException

from app.services.translator import (
    detect_language,
    get_available_languages,
    get_indian_languages,
    translate_response_to_languages,
    translate_text,
)

router = APIRouter(prefix="/api/language", tags=["Language"])


@router.get("/available")
async def get_languages():
    """Get all supported languages."""
    all_langs = await get_available_languages()
    indian_langs = await get_indian_languages()
    
    return {
        "all_languages": [
            {"code": code, "name": name} for code, name in all_langs.items()
        ],
        "indian_languages": [
            {"code": code, "name": name} for code, name in indian_langs.items()
        ]
    }


@router.post("/detect")
async def detect_language_endpoint(text: str):
    """Detect language of input text."""
    if not text or len(text.strip()) < 1:
        raise HTTPException(status_code=400, detail="Text required")
    
    result = await detect_language(text)
    return result


@router.post("/translate")
async def translate_endpoint(
    text: str,
    target_language: str = "en",
    source_language: str = "en"
):
    """Translate text to target language."""
    if not text or len(text.strip()) < 1:
        raise HTTPException(status_code=400, detail="Text required")
    
    if not target_language:
        raise HTTPException(status_code=400, detail="Target language required")
    
    result = await translate_text(
        text=text,
        target_language=target_language,
        source_language=source_language
    )
    
    return result


@router.post("/translate-multi")
async def translate_multi_endpoint(
    text: str,
    target_languages: list[str] = None,
    source_language: str = "en"
):
    """Translate text to multiple languages."""
    if not text or len(text.strip()) < 1:
        raise HTTPException(status_code=400, detail="Text required")
    
    result = await translate_response_to_languages(
        response_text=text,
        target_languages=target_languages,
        source_language=source_language
    )
    
    return result
