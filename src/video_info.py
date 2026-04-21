import json
import subprocess
import os
from typing import Tuple, Optional

from .datatypes import VideoInfo
from .utils import Config


def probe_video(video_path: str, config: Config) -> VideoInfo:
    """Get video metadata using ffprobe."""
    cmd = [
        config.ffmpeg_path.replace("ffmpeg", "ffprobe"),
        "-v", "error",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        video_path
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {result.stderr}")

    data = json.loads(result.stdout)

    # Find video stream
    video_stream = None
    for stream in data["streams"]:
        if stream["codec_type"] == "video":
            video_stream = stream
            break

    if not video_stream:
        raise ValueError("No video stream found")

    duration = float(data["format"]["duration"])
    width = int(video_stream["width"])
    height = int(video_stream["height"])
    # Parse frame rate (format "num/den")
    num, den = map(int, video_stream["r_frame_rate"].split('/'))
    fps = num / den

    title = os.path.splitext(os.path.basename(video_path))[0]

    return VideoInfo(
        path=video_path,
        title=title,
        duration=duration,
        width=width,
        height=height,
        fps=fps
    )
