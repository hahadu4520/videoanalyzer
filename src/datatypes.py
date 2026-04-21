from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class VideoInfo:
    path: str
    title: str
    duration: float        # total seconds
    width: int
    height: int
    fps: float


@dataclass
class DialogueLine:
    start_time: float
    end_time: float
    text: str


@dataclass
class ShotAnalysis:
    shot_size: str           # 远景/全景/中景/近景/特写/大特写
    camera_movement: str     # 固定/推/拉/摇/移/跟/升降/甩/其他
    composition: str         # 构图特点
    content: str             # 画面内容描述
    lighting: str            # 光影特点
    transition: str          # 硬切/叠化/淡入淡出/划像/其他
    note: Optional[str] = None  # 简要评析


@dataclass
class Shot:
    shot_id: int
    start_time: float
    end_time: float
    frame_path: Optional[str] = None
    dialogue: List[DialogueLine] = field(default_factory=list)
    analysis: Optional[ShotAnalysis] = None

    @property
    def duration(self) -> float:
        return self.end_time - self.start_time


@dataclass
class Statistics:
    total_shots: int
    total_duration: float
    avg_shot_duration: float
    shot_size_distribution: dict[str, int]
    camera_movement_distribution: dict[str, int]


@dataclass
class ProjectData:
    video: VideoInfo
    shots: List[Shot]
    statistics: Optional[Statistics] = None