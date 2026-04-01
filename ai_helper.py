"""
ROSE Shared AI Helper — wraps Gemini API calls with usage tracking.
"""

import google.generativeai as genai
from config import GEMINI_API_KEY, GEMINI_MODEL
from api_tracker import APITracker

# Configure once
genai.configure(api_key=GEMINI_API_KEY)

_tracker = APITracker()


def ask_gemini(prompt: str, app_name: str = "rose", system_instruction: str = None) -> str:
    """
    Send a prompt to Gemini and return the response text.
    Automatically tracks API usage.
    """
    try:
        model_kwargs = {}
        if system_instruction:
            model_kwargs["system_instruction"] = system_instruction

        model = genai.GenerativeModel(GEMINI_MODEL, **model_kwargs)
        response = model.generate_content(prompt)

        # Track usage
        prompt_tokens = 0
        completion_tokens = 0
        if hasattr(response, "usage_metadata") and response.usage_metadata:
            prompt_tokens = getattr(response.usage_metadata, "prompt_token_count", 0) or 0
            completion_tokens = getattr(response.usage_metadata, "candidates_token_count", 0) or 0

        _tracker.track(
            app_name=app_name,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            model=GEMINI_MODEL,
        )

        return response.text
    except Exception as e:
        return f"[AI Error] {str(e)}"


def ask_gemini_stream(prompt: str, app_name: str = "rose", system_instruction: str = None):
    """
    Stream a response from Gemini. Yields text chunks.
    """
    try:
        model_kwargs = {}
        if system_instruction:
            model_kwargs["system_instruction"] = system_instruction

        model = genai.GenerativeModel(GEMINI_MODEL, **model_kwargs)
        response = model.generate_content(prompt, stream=True)

        full_text = ""
        for chunk in response:
            if chunk.text:
                full_text += chunk.text
                yield chunk.text

        _tracker.track(app_name=app_name, prompt_tokens=0, completion_tokens=0, model=GEMINI_MODEL)
    except Exception as e:
        yield f"[AI Error] {str(e)}"
