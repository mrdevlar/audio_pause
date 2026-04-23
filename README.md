# Audio Pause Extension Tool

A command-line Python tool that analyzes audio files, detects silence regions, and extends them by a user-specified multiplier factor.

### "Author's Note"
This program was made as a test of "vibe coding" a simple command line app that I found for studying Dutch language dialogs. 

It was made using Qwen3.6-35B-A3B and Roo Code. 

It does the task I need it for, yet, you may notice the disturbing lack of guardrails or tests here. So Caveat Emptor if you decide to use it. 

## Features

- **Multi-format support**: WAV, MP3, OGG, and FLAC audio files
- **Silence scaling**: Extends detected silence by a configurable multiplier
- **Configurable detection**: Adjustable silence threshold and minimum duration
- **Batch processing**: Process all audio files in a folder with the same parameters
- **Detailed reporting**: Shows silence statistics before and after processing
- **Command-line interface**: Easy integration into scripts and workflows

## Installation

### Prerequisites

1. **Python 3.7+** must be installed
2. **ffmpeg** must be installed for MP3, OGG, and FLAC support

#### Installing ffmpeg

**Windows:**
```powershell
# Using Chocolatey
choco install ffmpeg

# Or download from https://ffmpeg.org/download.html and add to PATH
```

**macOS:**
```bash
brew install ffmpeg
```

**Linux:**
```bash
# Debian/Ubuntu
sudo apt-get install ffmpeg

# Fedora
sudo dnf install ffmpeg

# Arch
sudo pacman -S ffmpeg
```

### Install Python Dependencies

```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage

```bash
python main.py -i input_audio.mp3 -o output_audio.mp3
```

This will increase all silence durations by 5× the original duration.

### Command-Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `-i`, `--input` | Input audio file path (or use `--folder`) | — |
| `-f`, `--folder` | Folder containing audio files to process (mutually exclusive with `--input`) | — |
| `-o`, `--output` | Output audio file path (ignored when using `--folder`) | `<input>_pauses.<ext>` |
| `-m`, `--multiplier` | Silence duration multiplier | `5.0` |
| `-t`, `--threshold` | Silence threshold in dBFS | `-40.0` |
| `-s`, `--min-silence-duration` | Minimum silence duration in ms | `750` |
| `-b`, `--overlap` | Overlap buffer in ms before silence to preserve trailing speech | `150.0` |

> **Note:** `--input` and `--folder` are mutually exclusive. You must specify exactly one.

### Examples

#### Double silence duration
```bash
python main.py -i recording.mp3 -o extended.mp3
```

#### Triple silence with custom threshold
```bash
python main.py -i podcast.ogg -o podcast_long.ogg -m 3.0 -t -35.0
```

#### Use shorter minimum silence duration
```bash
python main.py -i speech.flac -o speech_extended.wav -m 2.0 -s 500
```

#### Use default output filename
```bash
python main.py -i audio.wav -m 1.5
```

#### Process all files in a folder
```bash
python main.py -f ./recordings -m 3.0 -t -35.0
```

This will process all `.wav`, `.mp3`, `.ogg`, and `.flac` files in the `./recordings` directory, applying the same parameters to each file. Output files will be saved in the same directory with `_pauses` appended before the extension (e.g., `recording.mp3` → `recording_pauses.mp3`).

## Folder Processing

When using `--folder`, the tool:

1. Scans the specified directory for supported audio files (top-level only, no recursion)
2. Processes each file with the same parameters
3. Saves output files in the same directory with `_pauses` suffix
4. Skips files that fail to process and continues with the rest
5. Prints a batch summary at the end showing success/failure status for each file

**Example output:**
```
==================================================
=== Batch Processing Summary ===
==================================================
  Total files:  5
  Successful:   4
  Failed:       1
--------------------------------------------------

File Details:
  [OK] ./recordings/audio1.wav -> ./recordings/audio1_pauses.wav
  [OK] ./recordings/audio2.wav -> ./recordings/audio2_pauses.wav
  [OK] ./recordings/audio3.mp3 -> ./recordings/audio3_pauses.mp3
  [NO SILENCE] ./recordings/audio4.mp3 -> ./recordings/audio4_pauses.mp3
  [FAIL] ./recordings/corrupted.ogg: Invalid or corrupted audio file

==================================================
```

## How It Works

1. **Load**: The input audio file is loaded into memory using `pydub`
2. **Detect**: Silence regions are identified based on the configured threshold and minimum duration
3. **Extend**: Each detected silence region is replaced with silence of the new duration (original × multiplier)
4. **Save**: The modified audio is saved to the output file

## Silence Detection

Silence is detected using the following criteria:

- **Threshold (dBFS)**: Audio samples below this decibel level are considered silent. Lower values (e.g., -50 dB) require quieter audio to be silent, while higher values (e.g., -30 dB) will detect more segments as silence.

- **Minimum Duration (ms)**: Only silence regions lasting at least this many milliseconds are detected. This prevents short pauses between words from being treated as silence.

## Output Report

After processing, the tool displays a detailed report:

```
==================================================
=== Audio Pause Extension Report ===
==================================================
  Input file:     recording.mp3
  Output file:    extended.mp3
  Input duration:  05:30
  Output duration: 10:45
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

## Project Structure

```
audio_pause/
├── main.py                 # Main entry point
├── cli.py                  # Command-line interface
├── silence_detector.py     # Silence detection logic
├── audio_processor.py      # Audio manipulation logic
├── utils.py                # Helper utilities
├── __init__.py             # Package initialization
├── requirements.txt        # Python dependencies
└── README.md               # This file
```

## Requirements

| Package | Version | Purpose |
|---------|---------|---------|
| pydub | >= 0.25.1 | Audio processing |

## Troubleshooting

### "ffmpeg not found" Error

This error occurs when ffmpeg is not installed or not in PATH. Install ffmpeg following the instructions in the Prerequisites section above.

### No Silence Detected

Try adjusting the detection parameters:
- Lower the threshold (e.g., `-t -50.0`) to detect quieter silence
- Lower the minimum silence duration (e.g., `-s 500`) to detect shorter pauses

### Output File Quality

- WAV format is lossless and recommended for editing
- MP3/OGG are lossy - consider converting to WAV before editing, then back to compressed format after

## License

MIT License
