"""Language translation service supporting Indian languages."""

import asyncio
from typing import Optional, Dict

import httpx


# Supported Indian languages
SUPPORTED_LANGUAGES = {
    "en": "English",
    "hi": "Hindi",
    "te": "Telugu",
    "ta": "Tamil",
    "ka": "Kannada",
    "ml": "Malayalam",
    "mr": "Marathi",
    "gu": "Gujarati",
    "bn": "Bengali",
    "pa": "Punjabi",
}

INDIAN_LANGUAGES = {
    "hi": "Hindi",
    "te": "Telugu",
    "ta": "Tamil",
    "ka": "Kannada",
    "ml": "Malayalam",
    "mr": "Marathi",
    "gu": "Gujarati",
    "bn": "Bengali",
    "pa": "Punjabi",
}


async def translate_text(
    text: str,
    target_language: str = "en",
    source_language: str = "en"
) -> Dict[str, str]:
    """
    Translate text to target language using Google Translate API.
    
    Args:
        text: Text to translate
        target_language: Language code (e.g., "hi", "te")
        source_language: Source language code (default "en")
    
    Returns:
        {
            "original": original_text,
            "translated": translated_text,
            "source_lang": source_language,
            "target_lang": target_language,
            "source_lang_name": language_name,
            "target_lang_name": language_name
        }
    """
    if not text or len(text.strip()) < 1:
        return {
            "original": text,
            "translated": text,
            "source_lang": source_language,
            "target_lang": target_language,
            "source_lang_name": SUPPORTED_LANGUAGES.get(source_language, "Unknown"),
            "target_lang_name": SUPPORTED_LANGUAGES.get(target_language, "Unknown"),
        }
    
    # If same language, return as-is
    if source_language == target_language:
        return {
            "original": text,
            "translated": text,
            "source_lang": source_language,
            "target_lang": target_language,
            "source_lang_name": SUPPORTED_LANGUAGES.get(source_language, "Unknown"),
            "target_lang_name": SUPPORTED_LANGUAGES.get(target_language, "Unknown"),
        }
    
    try:
        # Using Google Translate API (free tier)
        async with httpx.AsyncClient(timeout=30.0) as client:
            # Use POST method to handle long texts (no URL length limit)
            translate_url = "https://translate.google.com/translate_a/single"
            
            params = {
                "client": "gtx",
                "sl": source_language,
                "tl": target_language,
                "dt": "t"
            }
            
            try:
                # Use POST to send the text (handles unlimited length)
                response = await client.post(
                    translate_url,
                    params=params,
                    data={"q": text},
                    headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                    }
                )
                
                print(f"[TRANSLATE] POST request for {source_language}→{target_language}. Response status: {response.status_code}")
                
                if response.status_code == 200:
                    # Parse response (Google Translate returns JSON array)
                    # Format: [[[translated_chunk_1, original_chunk_1], [translated_chunk_2, original_chunk_2], ...], ...]
                    data = response.json()
                    
                    if data and len(data) > 0 and isinstance(data[0], list) and len(data[0]) > 0:
                        # Collect all translation chunks
                        translated_parts = []
                        for chunk_idx, chunk in enumerate(data[0]):
                            if isinstance(chunk, list) and len(chunk) > 0:
                                # First element is the translated chunk
                                translated_parts.append(chunk[0])
                        
                        if translated_parts:
                            # Join all chunks to get complete translation
                            translated = "".join(translated_parts)
                            print(f"[TRANSLATE] ✓ Translation complete: {len(translated_parts)} chunks, {len(translated)} chars")
                            return {
                                "original": text,
                                "translated": translated,
                                "source_lang": source_language,
                                "target_lang": target_language,
                                "source_lang_name": SUPPORTED_LANGUAGES.get(source_language, "Unknown"),
                                "target_lang_name": SUPPORTED_LANGUAGES.get(target_language, "Unknown"),
                            }
                
                # If parsing failed, log and fallback
                print(f"[TRANSLATE] ⚠️ Failed to parse translation response for {target_language}")
                print(f"[TRANSLATE] Response data structure: {type(data)}, length: {len(data) if isinstance(data, list) else 'N/A'}")
                return {
                    "original": text,
                    "translated": text,
                    "source_lang": source_language,
                    "target_lang": target_language,
                    "source_lang_name": SUPPORTED_LANGUAGES.get(source_language, "Unknown"),
                    "target_lang_name": SUPPORTED_LANGUAGES.get(target_language, "Unknown"),
                    "error": "Translation service unavailable"
                }
                
            except Exception as e:
                print(f"[TRANSLATE] ⚠️ Error during translation request for {target_language}: {e}")
                # Fallback to no translation
                return {
                    "original": text,
                    "translated": text,
                    "source_lang": source_language,
                    "target_lang": target_language,
                    "source_lang_name": SUPPORTED_LANGUAGES.get(source_language, "Unknown"),
                    "target_lang_name": SUPPORTED_LANGUAGES.get(target_language, "Unknown"),
                    "error": "Translation service unavailable"
                }
    except Exception as e:
        print(f"[TRANSLATE] Translation error: {e}")
        return {
            "original": text,
            "translated": text,
            "source_lang": source_language,
            "target_lang": target_language,
            "source_lang_name": SUPPORTED_LANGUAGES.get(source_language, "Unknown"),
            "target_lang_name": SUPPORTED_LANGUAGES.get(target_language, "Unknown"),
            "error": str(e)
        }


async def detect_language(text: str) -> Dict[str, any]:
    """
    Detect the language of the input text.
    
    Returns:
        {
            "language": language_code,
            "language_name": language_name,
            "confidence": confidence_score,
            "is_indian": is_indian_language
        }
    """
    if not text or len(text.strip()) < 1:
        return {
            "language": "unknown",
            "language_name": "Unknown",
            "confidence": 0.0,
            "is_indian": False
        }
    
    try:
        # Simple heuristic detection for Indian languages
        # In production, use a proper language detection library
        import re
        
        # Detect by script patterns (very simplified)
        text_sample = text[:200]
        
        # Devanagari script: Hindi, Marathi, Sanskrit
        if re.search(r'[\u0900-\u097F]', text_sample):
            if "र्ण" in text_sample or "ट्" in text_sample:
                return {
                    "language": "hi",
                    "language_name": "Hindi",
                    "confidence": 0.85,
                    "is_indian": True
                }
            return {
                "language": "hi",
                "language_name": "Hindi",
                "confidence": 0.8,
                "is_indian": True
            }
        
        # Telugu script: Telugu
        if re.search(r'[\u0C00-\u0C7F]', text_sample):
            return {
                "language": "te",
                "language_name": "Telugu",
                "confidence": 0.9,
                "is_indian": True
            }
        
        # Tamil script: Tamil
        if re.search(r'[\u0B80-\u0BFF]', text_sample):
            return {
                "language": "ta",
                "language_name": "Tamil",
                "confidence": 0.9,
                "is_indian": True
            }
        
        # Kannada script: Kannada
        if re.search(r'[\u0C80-\u0CFF]', text_sample):
            return {
                "language": "ka",
                "language_name": "Kannada",
                "confidence": 0.9,
                "is_indian": True
            }
        
        # Malayalam script: Malayalam
        if re.search(r'[\u0D00-\u0D7F]', text_sample):
            return {
                "language": "ml",
                "language_name": "Malayalam",
                "confidence": 0.9,
                "is_indian": True
            }
        
        # Bengali script: Bengali
        if re.search(r'[\u0980-\u09FF]', text_sample):
            return {
                "language": "bn",
                "language_name": "Bengali",
                "confidence": 0.9,
                "is_indian": True
            }
        
        # Gujarati script: Gujarati
        if re.search(r'[\u0A80-\u0AFF]', text_sample):
            return {
                "language": "gu",
                "language_name": "Gujarati",
                "confidence": 0.9,
                "is_indian": True
            }
        
        # Default to English (Latin script)
        return {
            "language": "en",
            "language_name": "English",
            "confidence": 0.9,
            "is_indian": False
        }
    
    except Exception as e:
        print(f"[DETECT] Language detection error: {e}")
        return {
            "language": "en",
            "language_name": "English",
            "confidence": 0.5,
            "is_indian": False,
            "error": str(e)
        }


async def get_available_languages() -> Dict[str, str]:
    """Get all supported languages."""
    return SUPPORTED_LANGUAGES.copy()


async def get_indian_languages() -> Dict[str, str]:
    """Get only Indian languages."""
    return INDIAN_LANGUAGES.copy()


async def translate_response_to_languages(
    response_text: str,
    target_languages: list[str] = None,
    source_language: str = "en"
) -> Dict[str, any]:
    """
    Translate a response to multiple target languages.
    
    Args:
        response_text: Text to translate
        target_languages: List of language codes (default: all Indian languages)
        source_language: Source language code
    
    Returns:
        {
            "original": original_text,
            "source_language": source_language,
            "translations": {
                "hi": {"language": "Hindi", "text": "..."},
                "te": {"language": "Telugu", "text": "..."},
                ...
            }
        }
    """
    if target_languages is None:
        target_languages = list(INDIAN_LANGUAGES.keys())
    
    translations = {}
    
    # Translate to each target language in parallel
    tasks = []
    for lang in target_languages:
        if lang != source_language:
            tasks.append(
                translate_text(response_text, target_language=lang, source_language=source_language)
            )
        else:
            translations[lang] = {
                "language": SUPPORTED_LANGUAGES.get(lang, "Unknown"),
                "text": response_text
            }
    
    if tasks:
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for i, lang in enumerate([l for l in target_languages if l != source_language]):
            if isinstance(results[i], dict) and not isinstance(results[i], Exception):
                translations[lang] = {
                    "language": SUPPORTED_LANGUAGES.get(lang, "Unknown"),
                    "text": results[i].get("translated", response_text),
                    "error": results[i].get("error")
                }
    
    return {
        "original": response_text,
        "source_language": source_language,
        "source_language_name": SUPPORTED_LANGUAGES.get(source_language, "Unknown"),
        "translations": translations
    }
