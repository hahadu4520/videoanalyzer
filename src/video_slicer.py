import os
import subprocess
from typing import List

from .datatypes import Shot, VideoInfo
from .utils import Config, ensure_dir


def slice_shots(
    video_info: VideoInfo,
    shots: List[Shot],
    output_dir: str,
    config: Config
) -> None:
    """Slice video into individual shot clips."""
    ensure_dir(output_dir)

    for shot in shots:
        # Output filename: 0001_0012.5_中景.mp4
        analysis = shot.analysis
        shot_size = analysis.shot_size if analysis else "unknown"
        filename = f"{shot.shot_id:04d}_{shot.start_time:06.1f}_{shot_size}.mp4"
        output_path = os.path.join(output_dir, filename)

        # ffmpeg command: -ss before -i for faster seeking
        cmd = [
            config.ffmpeg_path,
            "-y",
            "-ss", f"{shot.start_time:.3f}",
            "-i", video_info.path,
            "-t", f"{shot.duration:.3f}",
            "-c:v", "libx264",
            "-crf", "23",
            "-preset", "medium",
            "-c:a", "aac",
            output_path
        ]

        result = subprocess.run(cmd, capture_output=True)
        if result.returncode != 0:
            print(f"Warning: failed to slice shot {shot.shot_id}: {result.stderr.decode()}")
            continue