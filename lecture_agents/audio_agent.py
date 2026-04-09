import json
import wave
import subprocess
import re
import time
from pathlib import Path
from google.genai import types

from .config import client, TTS_MODEL, TTS_VOICE

MAX_TTS_CHARS = 5000  # conservative limit per TTS call


def _save_pcm_as_wav(pcm_data: bytes, wav_path: str) -> str:
    """Save raw PCM data (24kHz, 16-bit, mono) to a WAV file."""
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(pcm_data)
    return wav_path


def _wav_to_mp3(wav_path: str, mp3_path: str):
    """Convert WAV to MP3 using ffmpeg."""
    result = subprocess.run(
        ["ffmpeg", "-y", "-i", wav_path, "-codec:a", "libmp3lame", "-b:a", "192k", mp3_path],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg WAV→MP3 failed: {result.stderr}")


def _concat_wavs(wav_paths: list[str], output_wav: str):
    """Concatenate multiple WAV files into one using binary append of PCM frames."""
    with wave.open(output_wav, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(24000)
        for wp in wav_paths:
            with wave.open(wp, "rb") as inp:
                out.writeframes(inp.readframes(inp.getnframes()))


def _synthesize_chunk(text: str, max_retries: int = 5) -> bytes:
    """Call Gemini TTS for a single text chunk. Returns raw PCM bytes."""
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=TTS_MODEL,
                contents=text,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                voice_name=TTS_VOICE,
                            )
                        )
                    ),
                ),
            )
            return response.candidates[0].content.parts[0].inline_data.data
        except Exception as e:
            if attempt < max_retries - 1:
                wait = 2 ** (attempt + 1)
                print(f"    TTS call failed ({e}), retrying in {wait}s...")
                time.sleep(wait)
            else:
                raise


def _split_narration(text: str) -> list[str]:
    """Split narration into chunks that fit within the TTS character limit."""
    if len(text) <= MAX_TTS_CHARS:
        return [text]

    sentences = re.split(r'(?<=[.!?])\s+', text)
    chunks: list[str] = []
    current = ""

    for sentence in sentences:
        if len(current) + len(sentence) + 1 > MAX_TTS_CHARS:
            if current:
                chunks.append(current.strip())
            current = sentence
        else:
            current = f"{current} {sentence}" if current else sentence

    if current.strip():
        chunks.append(current.strip())

    return chunks if chunks else [text]


def _synthesize_narration(text: str, mp3_path: str, tmp_dir: Path):
    """Synthesize narration text to an MP3 file, handling chunking if needed."""
    chunks = _split_narration(text)

    if len(chunks) == 1:
        pcm_data = _synthesize_chunk(chunks[0])
        wav_path = str(tmp_dir / "chunk.wav")
        _save_pcm_as_wav(pcm_data, wav_path)
        _wav_to_mp3(wav_path, mp3_path)
        Path(wav_path).unlink(missing_ok=True)
    else:
        chunk_wavs: list[str] = []
        for j, chunk in enumerate(chunks):
            print(f"    Synthesizing chunk {j + 1}/{len(chunks)} ({len(chunk)} chars)...")
            pcm_data = _synthesize_chunk(chunk)
            cw = str(tmp_dir / f"chunk_{j:03d}.wav")
            _save_pcm_as_wav(pcm_data, cw)
            chunk_wavs.append(cw)

        merged_wav = str(tmp_dir / "merged.wav")
        _concat_wavs(chunk_wavs, merged_wav)
        _wav_to_mp3(merged_wav, mp3_path)

        for cw in chunk_wavs:
            Path(cw).unlink(missing_ok=True)
        Path(merged_wav).unlink(missing_ok=True)


def run(project_dir: str) -> list[str]:
    """Synthesize audio for each slide narration. Returns list of MP3 paths."""
    project = Path(project_dir)
    narration_path = project / "slide_description_narration.json"
    narrations = json.loads(narration_path.read_text(encoding="utf-8"))

    audio_dir = project / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    tmp_dir = project / "_audio_tmp"
    tmp_dir.mkdir(exist_ok=True)

    mp3_paths: list[str] = []

    for slide in narrations["slides"]:
        slide_num = slide["slide_number"]
        text = slide["narration"]
        mp3_file = audio_dir / f"slide_{slide_num:03d}.mp3"

        print(f"[Audio Agent] Synthesizing audio for slide {slide_num} ({len(text)} chars)...")
        _synthesize_narration(text, str(mp3_file), tmp_dir)
        mp3_paths.append(str(mp3_file))
        print(f"[Audio Agent] Wrote {mp3_file}")

    # Cleanup temp dir
    try:
        tmp_dir.rmdir()
    except OSError:
        pass

    return mp3_paths
