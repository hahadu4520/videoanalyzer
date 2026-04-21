from typing import List, Union
from dataclasses import dataclass

from scenedetect import VideoManager, SceneManager
from scenedetect.detectors import ContentDetector

from .datatypes import Shot, VideoInfo, DialogueLine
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


def merge_shots_by_dialogue(shots: List[Shot], dialogue: List[DialogueLine],
                           min_segment_duration: float = 5.0,
                           max_gap: float = 2.0) -> List[Shot]:
    """
    Merge shots based on dialogue paragraphs.
    Group consecutive dialogue segments into longer scenes based on duration.
    Default: aim for at least 5 seconds per scene.
    """
    if not dialogue:
        return shots

    # Sort dialogue by start time
    sorted_dialogue = sorted(dialogue, key=lambda d: d.start_time)

    # Group dialogue segments into longer scenes based on minimum duration
    scenes = []
    current_start = None
    current_end = None

    for seg in sorted_dialogue:
        if current_start is None:
            # Start new scene
            current_start = seg.start_time
            current_end = seg.end_time
        else:
            # Check if adding this segment keeps us under min duration
            current_duration = seg.end_time - current_start
            if current_duration < min_segment_duration:
                # Keep adding
                current_end = seg.end_time
            else:
                # Finish current scene, start new one
                scenes.append((current_start, current_end))
                current_start = seg.start_time
                current_end = seg.end_time

    # Add the last scene
    if current_start is not None:
        scenes.append((current_start, current_end))

    # Now map to shots - each scene includes all shots that overlap with it
    result = []
    current_id = 1

    for (start, end) in scenes:
        # Find all shots that overlap with this scene
        overlapping = []
        for shot in shots:
            if shot.start_time < end and shot.end_time > start:
                overlapping.append(shot)
        if overlapping:
            scene_start = overlapping[0].start_time
            scene_end = overlapping[-1].end_time
            result.append(Shot(
                shot_id=current_id,
                start_time=scene_start,
                end_time=scene_end
            ))
            current_id += 1

    # Handle any shots after the last dialogue
    if result and result[-1].end_time < shots[-1].end_time:
        result[-1].end_time = shots[-1].end_time

    # If result is empty, return original
    return result if result else shots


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
            if correction.start_shot_id <= 0 or correction.end_shot_id > len(new_shots):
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


def detect_shots_by_dialogue_gap(dialogue: List[DialogueLine], gap_threshold: float = 2.0) -> List[Shot]:
    """
    Detect scenes purely by dialogue gaps - NO content detection from video.
    Split when the gap between two dialogue lines is larger than threshold.
    This gives larger scenes grouped by natural conversation pauses.
    """
    if not dialogue:
        return []

    # Sort dialogue by start time
    sorted_dialogue = sorted(dialogue, key=lambda d: d.start_time)

    scenes = []
    current_id = 1
    current_start = sorted_dialogue[0].start_time
    current_end = sorted_dialogue[0].end_time

    for i in range(1, len(sorted_dialogue)):
        prev = sorted_dialogue[i-1]
        curr = sorted_dialogue[i]
        gap = curr.start_time - prev.end_time

        if gap > gap_threshold:
            # Gap is large enough - split here
            scenes.append(Shot(
                shot_id=current_id,
                start_time=current_start,
                end_time=current_end
            ))
            current_id += 1
            current_start = curr.start_time

        current_end = curr.end_time

    # Add the last scene
    scenes.append(Shot(
        shot_id=current_id,
        start_time=current_start,
        end_time=current_end
    ))

    return scenes