import os
import yaml
from typing import Any
from dataclasses import asdict

from .datatypes import ProjectData, Shot


class Config:
    def __init__(self, config_path: str = "config/config.yaml"):
        with open(config_path, "r", encoding="utf-8") as f:
            self.data = yaml.safe_load(f)

    def __getattr__(self, name: str) -> Any:
        return self.data.get(name)

    def get(self, name: str, default: Any = None) -> Any:
        return self.data.get(name, default)


def ensure_dir(path: str) -> None:
    """Create directory if it doesn't exist."""
    os.makedirs(path, exist_ok=True)


def get_safe_filename(title: str) -> str:
    """Convert title to safe filename."""
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in title)


def save_project_data(project_dir: str, data: ProjectData) -> None:
    """Save project data to JSON."""
    import json
    from dataclasses_json import dataclass_json

    output_path = os.path.join(project_dir, "data.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(asdict(data), f, ensure_ascii=False, indent=2)


def export_shots_csv(project_dir: str, shots: list[Shot]) -> None:
    """Export shots to CSV."""
    import csv
    output_path = os.path.join(project_dir, "shots.csv")
    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "shot_id", "start_time", "end_time", "duration",
            "frame_path", "shot_size", "camera_movement",
            "composition", "content", "lighting", "transition", "note", "dialogue"
        ])
        for shot in shots:
            dialogue_text = " ".join(d.text for d in shot.dialogue) if shot.dialogue else ""
            analysis = shot.analysis
            writer.writerow([
                shot.shot_id,
                f"{shot.start_time:.2f}",
                f"{shot.end_time:.2f}",
                f"{shot.duration:.2f}",
                shot.frame_path or "",
                analysis.shot_size if analysis else "",
                analysis.camera_movement if analysis else "",
                analysis.composition if analysis else "",
                analysis.content if analysis else "",
                analysis.lighting if analysis else "",
                analysis.transition if analysis else "",
                analysis.note if analysis and analysis.note else "",
                dialogue_text
            ])