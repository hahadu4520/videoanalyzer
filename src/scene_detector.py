from typing import List, Union
from dataclasses import dataclass

from scenedetect import VideoManager, SceneManager
from scenedetect.detectors import ContentDetector

from .datatypes import Shot, VideoInfo
from .utils import Config


@dataclass
class MergeCorrection:
    start_shot_id: int
    end_shot_id: int


@dataclass
class SplitCorrection:
    time: float  # seconds


Correction = Union[MergeCorrection, SplitCorrection]


def detect_scenes(video_info: VideoInfo, config: Config) -> List[Shot]:
    """Detect scenes using ContentDetector."""
    video_manager = VideoManager([video_info.path])
    scene_manager = SceneManager()
    scene_manager.add_detector(
        ContentDetector(threshold=config.scene_detection_threshold)
    )

    base_timecode = video_manager.get_base_timecode()
    video_manager.start()
    scene_manager.detect_scenes(frame_source=video_manager)
    scene_list = scene_manager.get_scene_list(base_timecode)
    video_manager.release()

    shots = []
    for i, (start, end) in enumerate(scene_list):
        shots.append(Shot(
            shot_id=i + 1,
            start_time=start.get_seconds(),
            end_time=end.get_seconds()
        ))

    return shots


def apply_corrections(shots: List[Shot], corrections: List[Correction]) -> List[Shot]:
    """Apply manual corrections to detected shots."""
    # Sort corrections by position to avoid messing up indices
    result = shots.copy()

    # Process splits first, then merges
    # We work with a list and build new list
    new_shots = []
    current_id = 1

    for shot in result:
        new_shots.append(Shot(
            shot_id=current_id,
            start_time=shot.start_time,
            end_time=shot.end_time
        ))
        current_id += 1

    # Apply splits
    for correction in corrections:
        if isinstance(correction, SplitCorrection):
            # Find which shot contains this time and split it
            for i, shot in enumerate(new_shots):
                if shot.start_time < correction.time < shot.end_time:
                    # Split into two shots
                    first = Shot(
                        shot_id=shot.shot_id,
                        start_time=shot.start_time,
                        end_time=correction.time
                    )
                    second = Shot(
                        shot_id=current_id,
                        start_time=correction.time,
                        end_time=shot.end_time
                    )
                    new_shots.pop(i)
                    new_shots.insert(i, second)
                    new_shots.insert(i, first)
                    # Reassign IDs
                    for j in range(i + 2, len(new_shots)):
                        new_shots[j].shot_id = j + 1
                    current_id += 1
                    break

    # Apply merges
    # Work backwards to keep indices correct
    for correction in corrections:
        if isinstance(correction, MergeCorrection):
            if correction.start_shot_id <= 0 or correction.end_shot_id >= len(new_shots) + 1:
                continue  # invalid, skip
            # Get start and end time
            start_time = new_shots[correction.start_shot_id - 1].start_time
            end_time = new_shots[correction.end_shot_id - 1].end_time
            # Remove from end to start
            for i in range(correction.end_shot_id - 1, correction.start_shot_id - 1, -1):
                new_shots.pop(i)
            # Insert merged shot
            new_shots.insert(
                correction.start_shot_id - 1,
                Shot(
                    shot_id=correction.start_shot_id,
                    start_time=start_time,
                    end_time=end_time
                )
            )
            # Reassign IDs
            for i in range(correction.start_shot_id, len(new_shots)):
                new_shots[i].shot_id = i + 1

    # Ensure consecutive IDs
    for i, shot in enumerate(new_shots):
        shot.shot_id = i + 1

    return new_shots