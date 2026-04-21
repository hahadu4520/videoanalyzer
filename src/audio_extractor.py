import os
import subprocess
from typing import List

import whisper

from .datatypes import DialogueLine, VideoInfo
from .utils import Config


def extract_audio(video_info: VideoInfo, output_path: str, config: Config) -> None:
    """Extract audio track from video to WAV."""
    cmd = [
        config.ffmpeg_path,
        "-y",
        "-i", video_info.path,
        "-vn",  # no video
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        output_path
    ]
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(f"Failed to extract audio: {result.stderr.decode()}")


def transcribe_audio(audio_path: str, config: Config, language: str = "zh") -> List[DialogueLine]:
    """Transcribe audio using Whisper."""
    model = whisper.load_model(config.whisper_model)
    result = model.transcribe(audio_path, language=language)

    dialogue = []
    for segment in result["segments"]:
        dialogue.append(DialogueLine(
            start_time=segment["start"],
            end_time=segment["end"],
            text=segment["text"].strip()
        ))

    return dialogue