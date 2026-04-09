"""
Agentic Video Lecture Pipeline
==============================
Entrypoint that orchestrates the full pipeline:
  1. Style profiling from lecture transcript
  2. PDF rasterization + slide description generation
  3. Premise generation
  4. Arc generation
  5. Per-slide narration generation
  6. TTS audio synthesis
  7. Video assembly
"""

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="Agentic Video Lecture Pipeline")
    parser.add_argument(
        "--pdf",
        default=str(ROOT / "Lecture_17_AI_screenplays.pdf"),
        help="Path to the lecture PDF slide deck",
    )
    parser.add_argument(
        "--transcript",
        default=str(ROOT / "lecture transcript file.docx"),
        help="Path to the lecture transcript .docx file",
    )
    args = parser.parse_args()

    pdf_path = Path(args.pdf).resolve()
    transcript_path = Path(args.transcript).resolve()

    if not pdf_path.exists():
        print(f"ERROR: PDF not found: {pdf_path}")
        sys.exit(1)
    if not transcript_path.exists():
        print(f"ERROR: Transcript not found: {transcript_path}")
        sys.exit(1)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    project_dir = ROOT / "projects" / f"project_{timestamp}"
    project_dir.mkdir(parents=True, exist_ok=True)

    style_path = ROOT / "style.json"

    print("=" * 60)
    print("  Agentic Video Lecture Pipeline")
    print(f"  PDF:        {pdf_path.name}")
    print(f"  Transcript: {transcript_path.name}")
    print(f"  Project:    {project_dir.name}")
    print("=" * 60)

    pipeline_start = time.time()

    # ── Step 1: Style Agent ──
    print("\n[1/7] Running Style Agent...")
    step_start = time.time()
    from lecture_agents import style_agent
    style_agent.run(str(transcript_path), str(style_path))
    print(f"  Done in {time.time() - step_start:.1f}s\n")

    # ── Step 2: Slide Description Agent ──
    print("[2/7] Running Slide Description Agent...")
    step_start = time.time()
    from lecture_agents import slide_description_agent
    slide_description_agent.run(str(pdf_path), str(project_dir))
    print(f"  Done in {time.time() - step_start:.1f}s\n")

    # ── Step 3: Premise Agent ──
    print("[3/7] Running Premise Agent...")
    step_start = time.time()
    from lecture_agents import premise_agent
    premise_agent.run(str(project_dir))
    print(f"  Done in {time.time() - step_start:.1f}s\n")

    # ── Step 4: Arc Agent ──
    print("[4/7] Running Arc Agent...")
    step_start = time.time()
    from lecture_agents import arc_agent
    arc_agent.run(str(project_dir))
    print(f"  Done in {time.time() - step_start:.1f}s\n")

    # ── Step 5: Narration Agent ──
    print("[5/7] Running Narration Agent...")
    step_start = time.time()
    from lecture_agents import narration_agent
    narration_agent.run(str(project_dir), str(style_path))
    print(f"  Done in {time.time() - step_start:.1f}s\n")

    # ── Step 6: Audio Synthesis ──
    print("[6/7] Running Audio Agent (Gemini TTS)...")
    step_start = time.time()
    from lecture_agents import audio_agent
    audio_agent.run(str(project_dir))
    print(f"  Done in {time.time() - step_start:.1f}s\n")

    # ── Step 7: Video Assembly ──
    print("[7/7] Running Video Assembly...")
    step_start = time.time()
    from lecture_agents import video_agent
    video_path = video_agent.run(str(project_dir), pdf_path.name)
    print(f"  Done in {time.time() - step_start:.1f}s\n")

    elapsed = time.time() - pipeline_start
    print("=" * 60)
    print(f"  Pipeline complete in {elapsed:.1f}s")
    print(f"  Video: {video_path}")
    print(f"  Project: {project_dir}")
    print("=" * 60)


if __name__ == "__main__":
    main()
