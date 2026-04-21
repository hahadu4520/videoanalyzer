from typing import List

from .datatypes import Shot, DialogueLine


def align_dialogue_to_shots(dialogue: List[DialogueLine], shots: List[Shot]) -> None:
    """Align dialogue lines to shots based on time overlap.

    Lines that span multiple shots are added to all overlapping shots.
    Modifies shots in place.
    """
    for line in dialogue:
        # Find which shots overlap with this line
        for shot in shots:
            # Check overlap
            if line.start_time < shot.end_time and line.end_time > shot.start_time:
                shot.dialogue.append(line)
