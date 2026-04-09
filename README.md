# Agentic Video Lecture Pipeline

A multi-stage AI pipeline that turns a PDF slide deck into a single narrated video lecture. The pipeline uses Gemini-powered agents for structured content generation (style profiling, slide descriptions, premise, arc, narration) followed by text-to-speech synthesis and ffmpeg-based video assembly.

## Prerequisites

- **Python 3.10+**
- **ffmpeg** installed and available on PATH
- **Gemini API key** from [Google AI Studio](https://aistudio.google.com/)

## Setup

1. Clone this repository.

2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Create a `.env` file in the repository root with your Gemini API key:
   ```
   GEMINI_API_KEY=your_api_key_here
   ```
   The pipeline also accepts the key under `REACT_APP_GEMINI_API_KEY`.

4. Ensure `ffmpeg` is installed:
   - **Windows**: Download from https://ffmpeg.org/download.html and add to PATH
   - **macOS**: `brew install ffmpeg`
   - **Linux**: `sudo apt install ffmpeg`

5. Place the lecture PDF (`Lecture_17_AI_screenplays.pdf`) in the repository root (already included).

## Running the Pipeline

```bash
python run_lecture_pipeline.py
```

Optional arguments:
- `--pdf PATH` — path to the PDF slide deck (default: `Lecture_17_AI_screenplays.pdf`)
- `--transcript PATH` — path to the lecture transcript .docx file (default: `lecture transcript file.docx`)

The pipeline will:
1. Analyze the instructor's speaking style from the transcript and produce `style.json`
2. Rasterize the PDF into per-slide PNG images
3. Generate slide descriptions with prior-slide context chaining
4. Generate a structured lecture premise
5. Generate a structured lecture arc
6. Generate per-slide narrations matching the instructor's style
7. Synthesize audio for each slide using Gemini TTS
8. Assemble the final narrated video as an .mp4

All outputs are written to a timestamped project folder under `projects/`.

## Repository Structure

```
├── README.md
├── requirements.txt
├── .gitignore
├── style.json                        # Instructor speaking style profile
├── Lecture_17_AI_screenplays.pdf      # Source slide deck
├── lecture transcript file.docx       # Source lecture transcript
├── run_lecture_pipeline.py            # Pipeline entrypoint
├── lecture_agents/                    # Agent modules
│   ├── config.py
│   ├── style_agent.py
│   ├── slide_description_agent.py
│   ├── premise_agent.py
│   ├── arc_agent.py
│   ├── narration_agent.py
│   ├── audio_agent.py
│   └── video_agent.py
└── projects/
    └── project_YYYYMMDD_HHMMSS/      # One folder per run
        ├── slide_description.json
        ├── premise.json
        ├── arc.json
        └── slide_description_narration.json
```

Generated media files (`slide_images/`, `audio/`, `*.mp4`) are produced at runtime and excluded from version control via `.gitignore`.
