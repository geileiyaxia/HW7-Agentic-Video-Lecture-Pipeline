import os
import re
import json
import time
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

GEMINI_API_KEY = (
    os.getenv("GEMINI_API_KEY")
    or os.getenv("REACT_APP_GEMINI_API_KEY")
    or ""
)

TEXT_MODEL = "gemini-2.5-flash"
TTS_MODEL = "gemini-2.5-flash-preview-tts"
TTS_VOICE = "Orus"

client = genai.Client(api_key=GEMINI_API_KEY)


def parse_json_response(text: str) -> dict | list:
    """Extract and parse JSON from a Gemini response, with multiple fallback strategies."""
    text = text.strip()

    # Strategy 1: extract from markdown code fence
    fence = re.search(r"```(?:json)?\s*\n([\s\S]*?)\n```", text)
    candidate = fence.group(1).strip() if fence else text

    # Strategy 2: direct parse
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        pass

    # Strategy 3: find the outermost { ... } or [ ... ]
    for open_ch, close_ch in [("{", "}"), ("[", "]")]:
        start = text.find(open_ch)
        end = text.rfind(close_ch)
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                pass

    raise ValueError(f"Could not parse JSON from response (first 500 chars): {text[:500]}")


def call_gemini(
    prompt: str | list,
    *,
    json_output: bool = False,
    max_retries: int = 5,
    image_parts: list | None = None,
) -> str:
    """Call Gemini text model with retry logic. Returns raw text response.

    When json_output=True, on JSON parse failure the call is retried with a
    stricter prompt suffix to coerce the model into producing valid JSON.
    """
    contents: list = []
    if isinstance(prompt, str):
        contents.append(types.Part.from_text(text=prompt))
    else:
        contents.extend(prompt)

    if image_parts:
        contents.extend(image_parts)

    config_kwargs: dict = {}
    if json_output:
        config_kwargs["response_mime_type"] = "application/json"

    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=TEXT_MODEL,
                contents=[types.Content(role="user", parts=contents)],
                config=types.GenerateContentConfig(**config_kwargs),
            )
            text = response.text

            if json_output:
                parse_json_response(text)

            return text
        except (json.JSONDecodeError, ValueError) as e:
            if attempt < max_retries - 1:
                wait = 2 ** attempt
                print(f"  JSON parse failed ({e}), retrying in {wait}s...")
                time.sleep(wait)
            else:
                raise
        except Exception as e:
            if attempt < max_retries - 1:
                wait = 2 ** attempt
                print(f"  Gemini call failed ({e}), retrying in {wait}s...")
                time.sleep(wait)
            else:
                raise


def load_image_part(image_path: str | Path) -> types.Part:
    """Load a PNG image file as a Gemini Part."""
    data = Path(image_path).read_bytes()
    return types.Part.from_bytes(data=data, mime_type="image/png")
