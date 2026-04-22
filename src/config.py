from dataclasses import dataclass
import yaml
import os
from typing import Optional


@dataclass
class WhisperConfig:
    model_name: str = "base"
    model_dir: Optional[str] = None


@dataclass
class FrameExtractionConfig:
    extract_middle_frame: bool = True
    quality: int = 95


@dataclass
class SlicingConfig:
    codec: str = "libx264"
    crf: int = 23


@dataclass
class Config:
    output_root: str = "./output"
    whisper: WhisperConfig = None
    frame_extraction: FrameExtractionConfig = None
    slicing: SlicingConfig = None

    def __post_init__(self):
        if self.whisper is None:
            self.whisper = WhisperConfig()
        if self.frame_extraction is None:
            self.frame_extraction = FrameExtractionConfig()
        if self.slicing is None:
            self.slicing = SlicingConfig()


def load_config(config_path: str = None) -> Config:
    """Load config from YAML file."""
    if config_path is None:
        default_path = os.path.join(os.path.dirname(__file__), "..", "config", "default.yaml")
        path = default_path if os.path.exists(default_path) else None
    else:
        path = config_path

    if path and os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return Config(**data)

    return Config()
