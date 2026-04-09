import json
from pathlib import Path
from .config import call_gemini, parse_json_response


PREMISE_PROMPT = """You are an expert at analyzing lecture content and extracting structured educational premises.

Given the following slide descriptions for an entire lecture deck, produce a structured lecture premise in JSON format.

The JSON must contain these fields:
- "thesis": the central thesis or main argument of the lecture
- "scope": what topics the lecture covers and its boundaries
- "learning_objectives": list of specific learning objectives students should achieve
- "audience": who the intended audience is
- "key_concepts": list of the most important concepts introduced
- "prerequisites": what knowledge the audience should already have
- "practical_applications": how the concepts can be applied in practice
- "lecture_type": the type of lecture (theoretical, practical, hands-on, etc.)

Return ONLY valid JSON, no other text.

=== SLIDE DESCRIPTIONS ===
{slide_descriptions}
"""


def run(project_dir: str) -> dict:
    """Generate a structured lecture premise from slide descriptions."""
    desc_path = Path(project_dir) / "slide_description.json"
    slide_descriptions = json.loads(desc_path.read_text(encoding="utf-8"))

    print("[Premise Agent] Generating lecture premise...")
    prompt = PREMISE_PROMPT.format(
        slide_descriptions=json.dumps(slide_descriptions, indent=2)
    )
    response = call_gemini(prompt, json_output=True)
    premise = parse_json_response(response)

    out_path = Path(project_dir) / "premise.json"
    out_path.write_text(json.dumps(premise, indent=2), encoding="utf-8")
    print(f"[Premise Agent] Wrote {out_path}")
    return premise
