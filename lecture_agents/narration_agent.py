import json
from pathlib import Path
from .config import call_gemini, parse_json_response, load_image_part


TITLE_SLIDE_PROMPT = """You are a lecture narrator. You will narrate a lecture slide deck as if you are the instructor giving a live lecture.

=== YOUR SPEAKING STYLE ===
{style}

=== LECTURE PREMISE ===
{premise}

=== LECTURE ARC ===
{arc}

=== ALL SLIDE DESCRIPTIONS ===
{slide_descriptions}

This is slide {slide_number} of {total_slides} — the TITLE SLIDE. Look at the slide image provided.

Since this is the title slide, you must:
1. Introduce yourself as the instructor of this course
2. Greet the audience warmly in the style described above
3. Give a brief, engaging summary of what today's lecture is about
4. Build excitement about the topic

Write the narration as spoken text (what the instructor would say out loud). Match the speaking style exactly — use the same tone, fillers, humor, and framing techniques described in the style profile. The narration should feel natural and conversational, not scripted.

Return ONLY valid JSON with these fields:
- "slide_number": {slide_number}
- "narration": the full narration text for this slide
"""

REGULAR_SLIDE_PROMPT = """You are a lecture narrator. You will narrate a lecture slide deck as if you are the instructor giving a live lecture.

=== YOUR SPEAKING STYLE ===
{style}

=== LECTURE PREMISE ===
{premise}

=== LECTURE ARC ===
{arc}

=== ALL SLIDE DESCRIPTIONS ===
{slide_descriptions}

=== NARRATIONS FOR PREVIOUS SLIDES ===
{prior_narrations}

This is slide {slide_number} of {total_slides}. Look at the slide image provided.

Write the narration for this slide as spoken text (what the instructor would say out loud). The narration should:
- Flow naturally from the previous slide's narration
- Cover all key points on this slide
- Match the speaking style exactly — use the same tone, fillers, humor, and framing techniques
- Feel natural and conversational, as if the instructor is speaking spontaneously
- Include transitions that connect this slide's content to what came before
- Be substantive enough to explain the slide content thoroughly

Return ONLY valid JSON with these fields:
- "slide_number": {slide_number}
- "narration": the full narration text for this slide
"""


def run(project_dir: str, style_path: str) -> dict:
    """Generate per-slide narrations using all context and prior narration chaining."""
    project = Path(project_dir)
    style = json.loads(Path(style_path).read_text(encoding="utf-8"))
    premise = json.loads((project / "premise.json").read_text(encoding="utf-8"))
    arc = json.loads((project / "arc.json").read_text(encoding="utf-8"))
    slide_desc = json.loads((project / "slide_description.json").read_text(encoding="utf-8"))

    total_slides = slide_desc["total_slides"]
    slides = slide_desc["slides"]
    slide_images_dir = project / "slide_images"

    narrations: list[dict] = []

    for i, slide_info in enumerate(slides):
        slide_num = i + 1
        print(f"[Narration Agent] Generating narration for slide {slide_num}/{total_slides}...")

        img_path = slide_images_dir / f"slide_{slide_num:03d}.png"
        image_part = load_image_part(img_path)

        style_str = json.dumps(style, indent=2)
        premise_str = json.dumps(premise, indent=2)
        arc_str = json.dumps(arc, indent=2)
        desc_str = json.dumps(slide_desc, indent=2)

        if slide_num == 1:
            prompt = TITLE_SLIDE_PROMPT.format(
                style=style_str,
                premise=premise_str,
                arc=arc_str,
                slide_descriptions=desc_str,
                slide_number=slide_num,
                total_slides=total_slides,
            )
        else:
            prior_lines = []
            for prev in narrations:
                prior_lines.append(
                    f"--- Slide {prev['slide_number']} ---\n{prev['narration']}"
                )
            prior_narrations_str = "\n\n".join(prior_lines) if prior_lines else "None yet."

            prompt = REGULAR_SLIDE_PROMPT.format(
                style=style_str,
                premise=premise_str,
                arc=arc_str,
                slide_descriptions=desc_str,
                prior_narrations=prior_narrations_str,
                slide_number=slide_num,
                total_slides=total_slides,
            )

        response = call_gemini(prompt, json_output=True, image_parts=[image_part])
        narration_data = parse_json_response(response)

        entry = {
            "slide_number": slide_num,
            "description": slide_info,
            "narration": narration_data.get("narration", ""),
        }
        narrations.append(entry)

    result = {"total_slides": total_slides, "slides": narrations}
    out_path = project / "slide_description_narration.json"
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"[Narration Agent] Wrote {out_path}")
    return result
