#!/usr/bin/env python3
import argparse
import os
import sys
import json

from src.utils import Config, ensure_dir, get_safe_filename, save_project_data, export_shots_csv
from src.video_info import probe_video
from src.scene_detector import detect_scenes, apply_corrections, Correction, MergeCorrection, SplitCorrection
from src.frame_extractor import extract_frames
from src.audio_extractor import extract_audio, transcribe_audio
from src.text_aligner import align_dialogue_to_shots
from src.html_generator import generate_preview_html, generate_final_html, calculate_statistics
from src.scene_analyzer import ClaudeAnalyzer
from src.video_slicer import slice_shots
from src.datatypes import ProjectData


def parse_args():
    parser = argparse.ArgumentParser(description="TV Shot Breakdown - 电视剧拉片分析工具")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # start command
    start_cmd = subparsers.add_parser("start", help="Start a new shot breakdown analysis")
    start_cmd.add_argument("video_path", help="Path to input video file")
    start_cmd.add_argument("--title", help="Custom title for the analysis")
    start_cmd.add_argument("--language", default="zh", help="Language for transcription, e.g. 'en' for English")
    start_cmd.add_argument("--by-dialogue", action="store_true", help="Merge shots by dialogue paragraphs (fewer, larger chunks)")
    start_cmd.add_argument("--dialogue-only", action="store_true", help="Detect scenes purely by dialogue gaps (skip video content detection)")
    start_cmd.add_argument("--gap-threshold", type=float, default=2.0, help="Split when gap between lines > this threshold (seconds)")

    # correct command
    correct_cmd = subparsers.add_parser("correct", help="Apply manual corrections and regenerate preview")
    correct_cmd.add_argument("project_id", help="Project directory name")
    correct_cmd.add_argument("--merge", help="Merge shots, e.g. 12:13 means merge 12 to 13")
    correct_cmd.add_argument("--split", help="Split at time, e.g. 45.5 means split at 45.5 seconds", type=float)

    # analyze command
    analyze_cmd = subparsers.add_parser("analyze", help="Run AI analysis after corrections")
    analyze_cmd.add_argument("project_id", help="Project directory name")
    analyze_cmd.add_argument("--force", action="store_true", help="Force re-analyze all shots")

    # generate command
    generate_cmd = subparsers.add_parser("generate", help="Regenerate HTML report")
    generate_cmd.add_argument("project_id", help="Project directory name")

    return parser.parse_args()


def load_project(project_dir: str) -> ProjectData:
    """Load project data from JSON."""
    with open(os.path.join(project_dir, "data.json"), "r", encoding="utf-8") as f:
        data = json.load(f)
    # Need to reconstruct dataclasses - we'll just keep the dict structure
    # and it works since we don't modify it much
    from src.datatypes import VideoInfo, Shot, DialogueLine, ShotAnalysis, Statistics

    # Reconstruct recursively
    dialogue = [DialogueLine(**d) for d in data["video"]]
    # ... let's do it properly:

    video = VideoInfo(**data["video"])
    shots = []
    for shot_dict in data["shots"]:
        shot = Shot(
            shot_id=shot_dict["shot_id"],
            start_time=shot_dict["start_time"],
            end_time=shot_dict["end_time"],
            frame_path=shot_dict["frame_path"],
            dialogue=[DialogueLine(**d) for d in shot_dict["dialogue"]],
        )
        if shot_dict.get("analysis"):
            shot.analysis = ShotAnalysis(**shot_dict["analysis"])
        shots.append(shot)
    stats = None
    if data.get("statistics"):
        stats = Statistics(**data["statistics"])

    return ProjectData(video=video, shots=shots, statistics=stats)


def main():
    args = parse_args()
    config = Config()

    if args.command == "start":
        # Start new project
        video_info = probe_video(args.video_path, config)
        if args.title:
            video_info.title = args.title

        project_slug = get_safe_filename(video_info.title)
        project_dir = os.path.join(config.output_root, project_slug)
        ensure_dir(project_dir)

        print(f"Extracting audio...")
        audio_path = os.path.join(project_dir, "audio.wav")
        extract_audio(video_info, audio_path, config)

        print(f"Transcribing dialogue... (this may take a while)")
        dialogue = transcribe_audio(audio_path, config, language=args.language)
        print(f"Transcribed {len(dialogue)} dialogue segments")

        # Detect shots
        if args.dialogue_only:
            # Pure dialogue gap detection - skip video content detection
            from src.scene_detector import detect_shots_by_dialogue_gap
            shots = detect_shots_by_dialogue_gap(dialogue, args.gap_threshold)
            print(f"Detected {len(shots)} shots purely by dialogue gaps (threshold > {args.gap_threshold}s)")
        else:
            # Normal detection using video content
            print(f"Detecting scenes...")
            shots = detect_scenes(video_info, config)
            print(f"Found {len(shots)} scenes")

            # Merge shots by dialogue if requested
            if args.by_dialogue:
                from src.scene_detector import merge_shots_by_dialogue
                original_count = len(shots)
                # Merge consecutive dialogue segments into scenes of at least 5 seconds
                shots = merge_shots_by_dialogue(shots, dialogue, min_segment_duration=5.0)
                print(f"Merged from {original_count} to {len(shots)} shots by dialogue")

        print(f"Extracting key frames...")
        frames_dir = os.path.join(project_dir, "frames")
        extract_frames(video_info, shots, frames_dir, config)

        align_dialogue_to_shots(dialogue, shots)

        print(f"Generating preview HTML...")
        preview_path = os.path.join(project_dir, "preview.html")
        generate_preview_html(video_info, shots, preview_path)

        # Calculate empty statistics
        stats = calculate_statistics(shots, video_info.duration)
        project_data = ProjectData(video=video_info, shots=shots, statistics=stats)
        save_project_data(project_dir, project_data)
        export_shots_csv(project_dir, shots)

        print(f"\nDone! Preview generated at: {preview_path}")
        print(f"Review the preview and tell me which shots to merge/split")
        print(f"Then run: python main.py correct {project_slug} ...")

    elif args.command == "correct":
        # Apply manual corrections
        project_slug = args.project_id
        project_dir = os.path.join(config.output_root, project_slug)

        # Load existing project
        project_data = load_project(project_dir)
        video_info = project_data.video
        shots = project_data.shots

        # Parse corrections
        corrections: list[Correction] = []

        if args.merge:
            # format: "start:end"
            start_str, end_str = args.merge.split(":")
            start_id = int(start_str)
            end_id = int(end_str)
            corrections.append(MergeCorrection(start_id, end_id))

        if args.split is not None:
            corrections.append(SplitCorrection(args.split))

        if not corrections:
            print("No corrections specified")
            sys.exit(1)

        print(f"Applying {len(corrections)} corrections...")
        shots = apply_corrections(shots, corrections)

        print(f"Re-extracting key frames...")
        frames_dir = os.path.join(project_dir, "frames")
        ensure_dir(frames_dir)
        # Remove old frames
        for f in os.listdir(frames_dir):
            os.remove(os.path.join(frames_dir, f))
        extract_frames(video_info, shots, frames_dir, config)

        # Align dialogue again (dialogue already stored in project_data)
        # We need to get all dialogue from old shots and re-align
        all_dialogue = []
        for shot in project_data.shots:
            all_dialogue.extend(shot.dialogue)
        # Deduplicate based on start/end
        seen = set()
        unique_dialogue = []
        for d in all_dialogue:
            key = (round(d.start_time, 2), round(d.end_time, 2))
            if key not in seen:
                seen.add(key)
                unique_dialogue.append(d)
        # Clear existing dialogue
        for shot in shots:
            shot.dialogue = []
        align_dialogue_to_shots(unique_dialogue, shots)

        print(f"Regenerating preview HTML...")
        preview_path = os.path.join(project_dir, "preview.html")
        generate_preview_html(video_info, shots, preview_path)

        # Save updated data
        stats = calculate_statistics(shots, video_info.duration)
        project_data = ProjectData(video=video_info, shots=shots, statistics=stats)
        save_project_data(project_dir, project_data)
        export_shots_csv(project_dir, shots)

        print(f"\nDone! Regenerated preview at: {preview_path}")

    elif args.command == "analyze":
        # Run AI analysis
        project_slug = args.project_id
        project_dir = os.path.join(config.output_root, project_slug)

        project_data = load_project(project_dir)
        video_info = project_data.video

        analyzer = ClaudeAnalyzer(config)
        analyzer.analyze_all(project_data.shots, project_dir, args.force)

        # Slice video into individual shot clips
        print(f"\nSlicing video into individual shot clips...")
        slices_dir = os.path.join(project_dir, "slices")
        slice_shots(video_info, project_data.shots, slices_dir, config)

        # Recalculate statistics with analysis
        stats = calculate_statistics(project_data.shots, video_info.duration)
        project_data.statistics = stats
        save_project_data(project_dir, project_data)
        export_shots_csv(project_dir, project_data.shots)

        # Generate final HTML report
        output_path = os.path.join(project_dir, "index.html")
        generate_final_html(project_data, output_path)

        print(f"\nAnalysis complete! Statistics:")
        if stats:
            print(f"  Total shots: {stats.total_shots}")
            print(f"  Analyzed: {sum(1 for s in project_data.shots if s.analysis)}")
            print(f"  Avg shot duration: {stats.avg_shot_duration:.2f}s")
        print(f"  Report: {output_path}")

    elif args.command == "generate":
        # Regenerate final HTML
        project_slug = args.project_id
        project_dir = os.path.join(config.output_root, project_slug)

        project_data = load_project(project_dir)
        output_path = os.path.join(project_dir, "index.html")

        # Ensure statistics are updated
        if project_data.shots and project_data.shots[0].analysis:
            stats = calculate_statistics(project_data.shots, project_data.video.duration)
            project_data.statistics = stats
            save_project_data(project_dir, project_data)

        generate_final_html(project_data, output_path)
        print(f"Generated final report: {output_path}")

    else:
        print(f"Unknown command: {args.command}")
        sys.exit(1)


if __name__ == "__main__":
    main()