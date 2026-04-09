import json
from pathlib import Path
from .config import call_gemini, parse_json_response


ARC_PROMPT = """You are an expert at analyzing lecture structure and narrative flow.

Given the lecture premise and all slide descriptions, produce a structured lecture arc in JSON format. The arc should describe how the lecture flows, how ideas build on each other, and the overall narrative progression.

The JSON must contain these fields:
- "overall_flow": a high-level description of how the lecture progresses
- "phases": a list of phase objects, each with:
    - "phase_number": integer
    - "title": name of this phase
    - "slides": list of slide numbers in this phase
    - "purpose": what this phase accomplishes
    - "key_ideas": list of main ideas in this phase
    - "transition_to_next": how this phase leads into the next one (empty string for the last phase)
- "narrative_progression": how the lecture builds understanding step by step
- "climax_point": the most important or complex point in the lecture
- "resolution": how the lecture wraps up and what students leave with

The arc must be consistent with the premise and accurately reflect the slide content. It should demonstrate how ideas build across the entire deck.

Return ONLY valid JSON, no other text.

=== PREMISE ===
{premise}

=== SLIDE DESCRIPTIONS ===
{slide_descriptions}
"""


def run(project_dir: str) -> dict:
    """Generate a structured lecture arc from premise and slide descriptions."""
    premise_path = Path(project_dir) / "premise.json"
    desc_path = Path(project_dir) / "slide_description.json"

    premise = json.loads(premise_path.read_text(encoding="utf-8"))
    slide_descriptions = json.loads(desc_path.read_text(encoding="utf-8"))

    print("[Arc Agent] Generating lecture arc...")
    prompt = ARC_PROMPT.format(
        premise=json.dumps(premise, indent=2),
        slide_descriptions=json.dumps(slide_descriptions, indent=2),
    )
    response = call_gemini(prompt, json_output=True)
    arc = parse_json_response(response)

    out_path = Path(project_dir) / "arc.json"
    out_path.write_text(json.dumps(arc, indent=2), encoding="utf-8")
    print(f"[Arc Agent] Wrote {out_path}")
    return arc
