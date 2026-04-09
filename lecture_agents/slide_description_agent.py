import json
from pathlib import Path
import fitz  # pymupdf
from PIL import Image
import io

from .config import call_gemini, parse_json_response, load_image_part


SLIDE_DESC_PROMPT = """You are an expert at analyzing lecture slide content.

You are describing slide {slide_number} of {total_slides} in a lecture deck.

{prior_context}

Now look at the current slide image (slide {slide_number}) and provide a detailed description. Include:
- The slide title
- All text content and bullet points
- Any diagrams, charts, tables, or visual elements
- The key concepts or ideas being presented
- How this slide relates to the previous slides (if any)

Return ONLY valid JSON with these fields:
- "slide_number": {slide_number}
- "title": the slide title
- "text_content": all text visible on the slide
- "visual_elements": description of any diagrams, images, tables, or charts
- "key_concepts": list of key concepts presented
- "relationship_to_prior": how this slide connects to previous slides (empty string for slide 1)
- "summary": a concise 2-3 sentence summary of what this slide conveys
"""


def rasterize_pdf(pdf_path: str, output_dir: str) -> list[str]:
    """Convert each PDF page to a PNG image. Returns list of image paths."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(pdf_path)
    image_paths = []

    for i, page in enumerate(doc):
        mat = fitz.Matrix(2, 2)  # 2x zoom for good resolution
        pix = page.get_pixmap(matrix=mat)

        img_bytes = pix.tobytes("png")
        img = Image.open(io.BytesIO(img_bytes))
        # Ensure even dimensions for video encoding
        w, h = img.size
        w = w if w % 2 == 0 else w + 1
        h = h if h % 2 == 0 else h + 1
        if (w, h) != img.size:
            img = img.resize((w, h), Image.LANCZOS)

        img_path = output_dir / f"slide_{i + 1:03d}.png"
        img.save(str(img_path), "PNG")
        image_paths.append(str(img_path))

    doc.close()
    print(f"[Slide Description Agent] Rasterized {len(image_paths)} slides to {output_dir}")
    return image_paths


def run(pdf_path: str, project_dir: str) -> dict:
    """Rasterize the PDF and generate chained slide descriptions."""
    slide_images_dir = Path(project_dir) / "slide_images"
    image_paths = rasterize_pdf(pdf_path, str(slide_images_dir))
    total_slides = len(image_paths)

    descriptions: list[dict] = []

    for i, img_path in enumerate(image_paths):
        slide_num = i + 1
        print(f"[Slide Description Agent] Describing slide {slide_num}/{total_slides}...")

        # Build prior context from all previous descriptions
        if descriptions:
            prior_context = (
                "Here are the full descriptions of all previous slides:\n"
                + json.dumps(descriptions, indent=2)
            )
        else:
            prior_context = "This is the first slide in the deck. There are no previous slides."

        prompt = SLIDE_DESC_PROMPT.format(
            slide_number=slide_num,
            total_slides=total_slides,
            prior_context=prior_context,
        )

        image_part = load_image_part(img_path)
        response = call_gemini(prompt, json_output=True, image_parts=[image_part])
        desc = parse_json_response(response)
        desc["slide_number"] = slide_num
        descriptions.append(desc)

    result = {"total_slides": total_slides, "slides": descriptions}
    out_path = Path(project_dir) / "slide_description.json"
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"[Slide Description Agent] Wrote {out_path}")
    return result
