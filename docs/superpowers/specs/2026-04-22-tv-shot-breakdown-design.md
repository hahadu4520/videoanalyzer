# TV Shot Breakdown - 影视剧拉片分析工具 Design Spec

> **Skill type:**  standalone open-source CLI tool for Claude Code users  
> **Goal:**  Automate the tedious parts of TV shot breakdown analysis, let Claude do the visual analysis interactively in-session

## Overview

`tv-shot-breakdown` is a command-line tool that prepares a video for interactive shot breakdown analysis in Claude Code. It automatically:
1. Extracts audio and transcribes dialogue with timestamps using OpenAI Whisper
2. Splits video into shots based on dialogue pauses (or video content change detection)
3. Extracts a key frame for each shot
4. Aligns dialogue segments to matching shots
5. After interactive analysis by Claude, slices the video into individual shot clips
6. Generates a beautiful HTML report with embedded video and statistics charts

**Target user:** Film students, critics, content creators, and TV fans who want to do structured shot breakdown analysis using Claude Code's vision capabilities.

## Architecture

### Directory Structure

```
tv-shot-breakdown/
├── main.py                 # CLI entry point (argparse)
├── requirements.txt        # Python dependencies
├── README.md              # Installation & usage instructions
├── src/
│   ├── __init__.py
│   ├── datatypes.py        # dataclass definitions
│   ├── config.py           # Configuration loading/saving
│   ├── utils.py            # Helper utilities
│   ├── video_info.py       # Probe video with ffprobe
│   ├── scene_detector.py   # Shot detection algorithms
│   ├── frame_extractor.py  # Extract key frame from each shot
│   ├── audio_extractor.py  # Extract audio from video
│   ├── text_aligner.py     # Align dialogue lines to shots
│   ├── html_generator.py   # Jinja2 HTML generation
│   ├── video_slicer.py     # Slice output individual shot clips
│   └── templates/
│       └── index.html      # Final report HTML template
└── config/
    └── default.yaml        # Default configuration
```

## Data Types

All data structures use Python dataclasses:

```python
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
    shot_size: str           # 远景/全景/中景/近景/特写/空镜 etc.
    camera_movement: str     # 固定/推/拉/摇/移/跟/升降/甩/其他
    composition: str         # 构图特点 description
    content: str             # 画面内容 description
    lighting: str            # 光影特点 description
    transition: str          # 硬切/叠化/淡入淡出/划像/其他
    note: Optional[str] = None  # 评析

@dataclass
class Shot:
    shot_id: int
    start_time: float
    end_time: float
    frame_path: Optional[str]  # extracted key frame
    video_path: Optional[str]  # sliced video clip (after slicing)
    dialogue: List[DialogueLine]
    analysis: Optional[ShotAnalysis]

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
    shots: list[Shot]
    statistics: Optional[Statistics]
```

## CLI Commands

| Command | Purpose |
|---------|---------|
| `tv-shot-breakdown start <video>` | Start new project, run automatic preparation (transcribe, detect shots, extract frames) |
| `tv-shot-breakdown correct <project> --merge 1:5` | Manually merge multiple shots into one |
| `tv-shot-breakdown correct <project> --split 45.5` | Manually split a shot at given timestamp |
| `tv-shot-breakdown analyze <project> [--force]` | Prepare for interactive analysis in Claude Code - lists which shots need analysis |
| `tv-shot-breakdown generate <project>` | Slice video clips, calculate statistics, generate final HTML report |

### Command Options for `start`

```
--title TEXT          Custom title for the project
--language TEXT      Whisper language code (default: zh)
--gap-threshold FLOAT  Split shot when dialogue gap > this (default: 2.0 seconds)
--dialogue-only       Shot detection purely by dialogue gaps (default/recommended)
--video-content       Shot detection combines pyscenedetect + dialogue alignment
--by-dialogue         Merge detected video scenes by dialogue paragraphs
```

## Workflow Step-by-Step

### Step 1: User starts new project

```bash
tv-shot-breakdown start --dialogue-only video.mp4 --title "Friends.S01E24"
```

What happens:
1. Probe video with `ffprobe` → `VideoInfo`
2. Extract audio track to WAV with `ffmpeg`
3. Run OpenAI Whisper transcription → get list of `DialogueLine` with timestamps
4. Detect shots:
   - `--dialogue-only`: split when gap between consecutive dialogue lines > `gap_threshold`
   - `--video-content`: run `scenedetect` to detect content changes, then align dialogue
5. Extract one middle frame from each shot → save JPEG to `output/{project}/frames/`
6. Align dialogue lines to shots based on timestamps
7. Generate preview HTML (without analysis)
8. Save `data.json` with all project data
9. Export CSV shot list for spreadsheet analysis

Output: `output/{project}/` directory with all prepared data. User opens preview HTML to verify shot splitting is correct.

### Step 2: User corrects shot boundaries (optional)

If shots are split wrong:
```bash
# Merge shots 12-15 into one
tv-shot-breakdown correct project-name --merge 12:15

# Split at 45.5 seconds
tv-shot-breakdown correct project-name --split 45.5
```

What happens:
- Applies correction to shot boundaries
- Re-extracts frames
- Re-aligns dialogue
- Regenerates preview HTML
- Saves updated JSON

### Step 3: Interactive analysis in Claude Code

User runs:
```bash
tv-shot-breakdown analyze project-name
```

Tool outputs:
```
Found 42 shots, 26 need analysis.
I will analyze them one by one interactively in this session.
```

**Claude Code workflow:**
1. Claude reads `data.json` from project
2. Finds all shots with `analysis is None`
3. For each unanalyzed shot, Claude:
   - Reads the key frame image
   - Reads the dialogue in that shot
   - Fills in the 7 analysis fields (shot_size, camera_movement, composition, content, lighting, transition, note)
   - Writes the analysis back to `data.json`
4. After all done, Claude can run `generate` command automatically

### Step 4: Generate final output

User or Claude runs:
```bash
tv-shot-breakdown generate project-name
```

What happens:
1. Slice original video into individual shot clips → `output/{project}/clips/shot_XXXX.mp4`
2. Calculate statistics: total shots, average duration, distribution of shot sizes and camera movements
3. Update `data.json` with statistics
4. Render final HTML report using Jinja2 template
5. Final HTML has:
   - Left sidebar: shot list with thumbnails
   - Right: Tab panes - "Shot Analysis" / "Statistics"
   - Each shot: embedded `<video>` plays the full shot clip, analysis cards, dialogue
   - Statistics tab: two pie charts (shot size distribution, camera movement distribution)

Output: `output/{project}/index.html` can be opened directly in browser.

## HTML Report Design

### Layout
- Full window height flex layout
- Top: Title bar with video info (duration, resolution, shot count)
- Tabs: "镜头分析" | "统计汇总"
- Left: 320px fixed sidebar with scrollable shot list (thumbnail + shot info)
- Right: Flexible content area

### Shot Analysis Tab
- Shot video fills width up to 70vh height
- Analysis grid of cards (each field one card)
  - Card: label + value
- Content description card (full width)
- Analysis/note card (full width)
- Dialogue block with all lines

### Statistics Tab
- 3 summary cards (total shots, total duration, average duration)
- Two pie charts side-by-side using Chart.js CDN
  - Shot size distribution
  - Camera movement distribution

### Interactive Features
- Click shot in sidebar → loads video and analysis
- Arrow key left/right navigation between shots
- Tab switching preserved

## Configuration

Default config `config/default.yaml`:

```yaml
output_root: ./output
whisper:
  model_name: base
  model_dir: ~/.cache/whisper
frame_extraction:
  extract_middle_frame: true
  quality: 95
slicing:
  codec: libx264
  crf: 23
```

User can override with `config/local.yaml` or command-line args.

## Dependencies

- Python 3.8+
- System installed `ffmpeg`
- `ffmpeg-python`
- `openai-whisper`
- `scenedetect`
- `jinja2`
- `pillow`
- `pydantic`
- `tqdm`
- `pyyaml`

## Statistics Calculation

After all analysis is complete:
- Count occurrences of each `shot_size` value → distribution dict
- Count occurrences of each `camera_movement` value → distribution dict
- Chart.js renders pie chart in HTML

## Key Design Decisions

1. **Interactive in-session analysis**: Claude (the running session) does the vision analysis directly, no API calls needed - user already has Claude Code running
2. **Dialogue-based splitting default**: Pure dialogue gap splitting proven more useful for TV drama than automatic content detection (which over-splits dialogue scenes)
3. **Embedded video in HTML**: Each shot directly playable in report, easier to review than static images
4. **JSON project storage**: All data in plain JSON, easy to post-process with other tools
5. **Correction workflow**: User can manually merge/split after automatic detection

## Success Criteria

- [ ] User can install with `pip install -r requirements.txt` + install ffmpeg
- [ ] User can run `start` on any video and get correctly split shots
- [ ] Claude Code can analyze interactively one shot at a time
- [ ] After analysis, `generate` produces working HTML with embedded playing videos and statistics
- [ ] Works for both TV drama episodes (~20-30min) and short film clips (~1-5min)
