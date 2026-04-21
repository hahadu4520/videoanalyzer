import os
import subprocess
from typing import List

from .datatypes import Shot, VideoInfo
from .utils import Config, ensure_dir


def extract_frames(
    video_info: VideoInfo,
    shots: List[Shot],
    output_dir: str,
    config: Config
) -> None:
    """Extract one frame at the start of each shot."""
    ensure_dir(output_dir)

    for shot in shots:
        # Extract frame at start_time
        output_path = os.path.join(output_dir, f"shot_{shot.shot_id:04d}.jpg")
        cmd = [
            config.ffmpeg_path,
            "-y",  # overwrite
            "-ss", f"{shot.start_time:.3f}",
            "-i", video_info.path,
            "-vframes", "1",
            "-q:v", f"{(100 - config.jpeg_quality) // 5 + 1}",  # ffmpeg uses 1-31
            output_path
        ]

        result = subprocess.run(cmd, capture_output=True)
        if result.returncode != 0:
            print(f"Warning: failed to extract frame for shot {shot.shot_id}")
            continue

        shot.frame_path = os.path.relpath(output_path, os.path.dirname(output_dir))
