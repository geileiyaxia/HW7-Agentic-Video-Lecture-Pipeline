import subprocess
import tempfile
from pathlib import Path


def _run_ffmpeg(args: list[str], description: str = ""):
    """Run an ffmpeg command, raising on failure."""
    cmd = ["ffmpeg", "-y"] + args
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"ffmpeg failed ({description}):\n{result.stderr}"
        )


def run(project_dir: str, pdf_name: str) -> str:
    """Assemble per-slide PNGs + MP3s into a single .mp4 lecture video."""
    project = Path(project_dir)
    slide_images_dir = project / "slide_images"
    audio_dir = project / "audio"

    slide_pngs = sorted(slide_images_dir.glob("slide_*.png"))
    slide_mp3s = sorted(audio_dir.glob("slide_*.mp3"))

    if len(slide_pngs) != len(slide_mp3s):
        raise ValueError(
            f"Mismatch: {len(slide_pngs)} PNGs vs {len(slide_mp3s)} MP3s"
        )

    segments_dir = project / "_segments"
    segments_dir.mkdir(exist_ok=True)
    segment_paths: list[Path] = []

    for i, (png, mp3) in enumerate(zip(slide_pngs, slide_mp3s)):
        seg_path = segments_dir / f"segment_{i + 1:03d}.mp4"
        print(f"[Video Agent] Creating segment {i + 1}/{len(slide_pngs)}...")

        _run_ffmpeg(
            [
                "-loop", "1",
                "-i", str(png),
                "-i", str(mp3),
                "-c:v", "libx264",
                "-tune", "stillimage",
                "-c:a", "aac",
                "-b:a", "192k",
                "-shortest",
                "-pix_fmt", "yuv420p",
                str(seg_path),
            ],
            description=f"segment {i + 1}",
        )
        segment_paths.append(seg_path)

    # Build concat list
    concat_file = segments_dir / "concat_list.txt"
    with open(concat_file, "w") as f:
        for seg in segment_paths:
            f.write(f"file '{seg.resolve()}'\n")

    # Derive output name from PDF name
    video_basename = Path(pdf_name).stem + ".mp4"
    output_path = project / video_basename

    print(f"[Video Agent] Concatenating {len(segment_paths)} segments...")
    _run_ffmpeg(
        [
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_file),
            "-c", "copy",
            str(output_path),
        ],
        description="concatenation",
    )

    # Clean up segments
    for seg in segment_paths:
        seg.unlink(missing_ok=True)
    concat_file.unlink(missing_ok=True)
    segments_dir.rmdir()

    print(f"[Video Agent] Final video: {output_path}")
    return str(output_path)
