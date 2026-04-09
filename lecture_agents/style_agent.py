import json
from pathlib import Path
from docx import Document
from .config import call_gemini, parse_json_response


STYLE_PROMPT = """You are an expert linguistics and communication analyst.

Analyze the following lecture transcript and produce a detailed JSON description of the instructor's speaking style. This style profile will be used to generate narration that mimics how this instructor speaks.

The JSON must have these fields:
- "tone": overall tone (e.g. casual, formal, energetic)
- "pacing": how the speaker paces their delivery
- "fillers": list of filler words/phrases the speaker uses
- "vocabulary_level": vocabulary sophistication level
- "engagement_style": how the speaker engages the audience
- "framing_techniques": how the speaker introduces and frames ideas
- "humor_style": the type of humor used, with examples
- "audience_interaction": how the speaker interacts with the audience
- "explanation_approach": how the speaker explains concepts
- "rhetorical_devices": rhetorical techniques used
- "example_patterns": how the speaker uses examples and analogies
- "personality_markers": distinctive personality traits evident in speech
- "transitions": how the speaker transitions between topics

Return ONLY valid JSON, no other text.

=== TRANSCRIPT ===
{transcript}
"""


def run(transcript_path: str, output_path: str) -> dict:
    """Analyze the instructor's speaking style from a .docx transcript."""
    print("[Style Agent] Reading transcript...")
    doc = Document(transcript_path)
    transcript_text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())

    print(f"[Style Agent] Transcript loaded ({len(transcript_text)} chars). Analyzing style...")
    prompt = STYLE_PROMPT.format(transcript=transcript_text)
    response = call_gemini(prompt, json_output=True)

    style = parse_json_response(response)

    out = Path(output_path)
    out.write_text(json.dumps(style, indent=2), encoding="utf-8")
    print(f"[Style Agent] Wrote {out}")
    return style
