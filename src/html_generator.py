import os
from typing import List
from collections import Counter
from jinja2 import Environment, FileSystemLoader

from .datatypes import Shot, VideoInfo, Statistics, ProjectData
from .utils import ensure_dir


def calculate_statistics(shots: List[Shot], total_duration: float) -> Statistics:
    """Calculate statistics from analyzed shots."""
    shot_size_counter = Counter()
    movement_counter = Counter()
    total_shots = len(shots)

    for shot in shots:
        if shot.analysis:
            shot_size_counter[shot.analysis.shot_size] += 1
            movement_counter[shot.analysis.camera_movement] += 1

    # Calculate average shot duration
    avg_duration = total_duration / total_shots if total_shots > 0 else 0

    return Statistics(
        total_shots=total_shots,
        total_duration=total_duration,
        avg_shot_duration=avg_duration,
        shot_size_distribution=dict(shot_size_counter),
        camera_movement_distribution=dict(movement_counter)
    )


def generate_preview_html(
    video_info: VideoInfo,
    shots: List[Shot],
    output_path: str
) -> None:
    """Generate preview HTML for manual correction."""
    env = Environment(loader=FileSystemLoader(
        os.path.join(os.path.dirname(__file__), "templates")
    ))
    template = env.get_template("preview.html")

    html = template.render(
        title=video_info.title,
        duration=video_info.duration,
        width=video_info.width,
        height=video_info.height,
        fps=video_info.fps,
        shots=shots
    )

    ensure_dir(os.path.dirname(output_path))
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)


def generate_final_html(
    project_data: ProjectData,
    output_path: str
) -> None:
    """Generate final HTML report with full analysis."""
    env = Environment(loader=FileSystemLoader(
        os.path.join(os.path.dirname(__file__), "templates")
    ))
    template = env.get_template("index.html")

    html = template.render(
        title=project_data.video.title,
        video=project_data.video,
        shots=project_data.shots,
        stats=project_data.statistics
    )

    ensure_dir(os.path.dirname(output_path))
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
