# Audio Pause Extension Tool - Architecture Design

## Overview

A command-line Python tool that analyzes audio files, detects silence regions, and extends them by a user-specified multiplier factor.

## Supported Formats

- WAV (uncompressed, native support)
- MP3 (compressed, requires decoding)
- OGG Vorbis (compressed)
- FLAC (lossless compressed)

## Technology Stack

| Component | Library |
|-----------|---------|
| Audio I/O and processing | `pydub` (wraps `ffmpeg`) |
| Silence detection | `pydub.silence` module |
| CLI argument parsing | `argparse` (standard library) |
| Audio format detection | `pydub.utils.mediainfo` |

> **Note:** `ffmpeg` must be installed on the system for MP3, OGG, and FLAC support.

## Project Structure

```
audio_pause/
├── requirements.txt
├── README.md
├── __init__.py
├── main.py                 # Entry point
├── cli.py                  # Command-line interface
├── silence_detector.py     # Silence detection logic
├── audio_processor.py      # Audio manipulation logic
└── utils.py                # Helper utilities
```

## Module Specifications

### 1. CLI Module (`cli.py`)

Handles all command-line argument parsing and validation.

#### Command-Line Arguments

```
python main.py -i <input_file> -o <output_file> [options]
```

| Argument | Flag | Type | Required | Default | Description |
|----------|------|------|----------|---------|-------------|
| Input file | `-i` / `--input` | string | Yes | — | Path to input audio file |
| Output file | `-o` / `--output` | string | No | `<input>_extended.<ext>` | Path for output audio file (preserves original extension) |
| Multiplier | `-m` / `--multiplier` | float | No | `5.0` | Factor to scale silence duration |
| Threshold | `-t` / `--threshold` | float | No | `-40.0` dB | Decibel level below which samples are considered silent |
| Min silence | `-s` / `min-silence-duration` | float | No | `750` ms | Minimum silence segment duration to detect |
| Overlap | `-b` / `--overlap` | float | No | `150.0` ms | Overlap buffer in ms before silence to preserve trailing speech |

#### Validation Rules

- Input file must exist and have a supported extension (`.wav`, `.mp3`, `.ogg`, `.flac`)
- Multiplier must be > 0.0
- Threshold must be a negative value (dBFS)
- Output directory must be writable

### 2. Silence Detector Module (`silence_detector.py`)

Identifies silence regions in audio segments.

#### Core Function: `detect_silence_ranges(audio_segment, threshold, min_duration)`

**Parameters:**
- `audio_segment` (pydub.AudioSegment): The audio to analyze
- `threshold` (float): dBFS threshold for silence
- `min_duration` (float): Minimum duration in milliseconds

**Returns:**
- List of tuples: `[(start_ms, end_ms), ...]`

**Algorithm:**
1. Use `pydub.silence.detect_silence()` with custom parameters
2. Filter detected regions by minimum duration
3. Return list of (start, end) timestamp tuples

#### Helper Function: `analyze_silence_stats(audio_segment, threshold, min_duration)`

**Returns:**
- Dictionary with statistics:
  - `total_silence_ms`: Total milliseconds of silence
  - `silence_count`: Number of silence regions
  - `avg_silence_duration_ms`: Average silence duration
  - `ranges`: List of (start_ms, end_ms) tuples

### 3. Audio Processor Module (`audio_processor.py`)

Handles audio loading, manipulation, and saving.

#### Core Function: `extend_silence(audio_segment, silence_ranges, multiplier)`

**Parameters:**
- `audio_segment` (pydub.AudioSegment): Original audio
- `silence_ranges` (list): List of (start_ms, end_ms) tuples
- `multiplier` (float): Scale factor for silence

**Returns:**
- New AudioSegment with extended silence

**Algorithm:**
1. Create empty AudioSegment for output
2. Iterate through silence_ranges:
   - Append non-silence portion from previous end to current start
   - Calculate original silence duration: `end_ms - start_ms`
   - Calculate new silence duration: `original_duration * multiplier`
    - Generate silence of new duration using `AudioSegment.silent(duration=..., frame_rate=...)`
    - Append silence
3. Append remaining audio after last silence range
4. Handle edge case: silence at beginning or end

#### Function: `load_audio(file_path)`

**Parameters:**
- `file_path` (string): Path to audio file

**Returns:**
- pydub.AudioSegment

**Supported formats:**
- `.wav` → `AudioSegment.from_wav()`
- `.mp3` → `AudioSegment.from_mp3()`
- `.ogg` → `AudioSegment.from_ogg()`
- `.flac` → `AudioSegment.from_flac()`

#### Function: `save_audio(audio_segment, output_path)`

**Parameters:**
- `audio_segment` (pydub.AudioSegment): Audio to save
- `output_path` (string): Output file path

**Logic:**
- Detect format from file extension
- Use appropriate save method:
  - `.wav` → `audio_segment.export(output_path, format="wav")`
  - `.mp3` → `audio_segment.export(output_path, format="mp3")`
  - `.ogg` → `audio_segment.export(output_path, format="ogg")`
  - `.flac` → `audio_segment.export(output_path, format="flac")`

### 4. Utilities Module (`utils.py`)

Helper functions for common operations.

#### Functions

| Function | Description |
|----------|-------------|
| `validate_input_file(path)` | Check file exists and has valid extension |
| `generate_default_output(input_path)` | Create default output filename |
| `format_duration(ms)` | Format milliseconds to human-readable string |
| `get_audio_info(file_path)` | Return metadata about audio file |

### 5. Main Entry Point (`main.py`)

Orchestrates the workflow.

#### Workflow

```mermaid
flowchart TD
    A[Parse CLI arguments] --> B[Validate input file]
    B --> C[Load audio segment]
    C --> D[Detect silence ranges]
    D --> E[Print silence statistics]
    E --> F[Extend silence by multiplier]
    F --> G[Save output audio]
    G --> H[Print summary report]
```

#### Main Function Logic

1. Parse and validate command-line arguments
2. Load input audio file
3. Detect silence regions using configured parameters
4. Display silence analysis statistics
5. Process audio to extend silence regions
6. Save output audio file
7. Display processing summary

## Data Flow

```mermaid
flowchart LR
    A[Input Audio File] --> B[Load Audio]
    B --> C[AudioSegment Object]
    C --> D[Silence Detection]
    D --> E[Silence Ranges List]
    E --> F[Silence Extension]
    F --> G[Modified AudioSegment]
    G --> H[Save Audio]
    H --> I[Output Audio File]
```

## Error Handling

| Error Case | Handling Strategy |
|------------|-------------------|
| File not found | Display error message with file path, exit with code 1 |
| Unsupported format | List supported formats, exit with code 1 |
| ffmpeg not installed | Display installation instructions for MP3/OGG/FLAC support |
| Invalid audio file | Display error, exit with code 1 |
| Write permission denied | Display error with output path, exit with code 1 |
| Invalid multiplier value | Display validation error, exit with code 1 |

## Example Usage

```bash
# Basic usage - double all silence durations
python main.py -i recording.mp3 -o extended.mp3

# Extend silence by 3x with custom threshold
python main.py -i podcast.ogg -o podcast_long.ogg -m 3.0 -t -35.0

# Analyze FLAC with 500ms minimum silence duration
python main.py -i music.flac -o music_extended.wav -m 2.0 -s 500

# Use default output filename (input name with suffix)
python main.py -i speech.wav -m 1.5
```

## Dependencies (`requirements.txt`)

```
pydub>=0.25.1
```

> **System requirement:** `ffmpeg` must be installed and available in PATH for MP3, OGG, and FLAC support.

## Output Report Format

After processing, the tool will display:

```
==================================================
=== Audio Pause Extension Report ===
==================================================
  Input file:     recording.mp3
  Output file:    extended.mp3
  Input duration:  05:30
  Output duration: 07:45
  Silence multiplier: 5.0x
--------------------------------------------------
  Silence Analysis:
    Original silence duration:  01:30
    Extended silence duration:  07:30
    Silence increase:           06:00
==================================================
  Processing complete!
==================================================
```
