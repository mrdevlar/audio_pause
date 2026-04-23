"""
Command-line interface for the Audio Pause Extension Tool.

Handles argument parsing, validation, and help messages.
"""

import argparse
import sys
from pathlib import Path
from typing import Optional

from utils import validate_input_file, generate_default_output, check_directory_writable


def parse_arguments(args: Optional[list] = None) -> argparse.Namespace:
    """
    Parse and validate command-line arguments.

    Args:
        args: Optional list of arguments (defaults to sys.argv[1:]).

    Returns:
        Parsed arguments namespace.

    Raises:
        SystemExit: If validation fails.
    """
    parser = argparse.ArgumentParser(
        prog="audio-pause",
        description=(
            "Audio Pause Extension Tool - Extends silence duration in audio files.\n\n"
            "This tool analyzes an audio file, detects silence regions, and "
            "extends them by a user-specified multiplier factor."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Double all silence durations
  python main.py -i recording.mp3 -o extended.mp3

  # Extend silence by 3x with custom threshold
  python main.py -i podcast.ogg -o podcast_long.ogg -m 3.0 -t -35.0

  # Use 500ms minimum silence duration
  python main.py -i music.flac -o music_extended.wav -m 2.0 -s 500

  # Use default output filename
  python main.py -i speech.wav -m 1.5

  # Process all audio files in a folder
  python main.py -f ./recordings -m 3.0 -t -35.0

Note: ffmpeg must be installed for MP3, OGG, and FLAC support.
        """,
    )

    # Input arguments (mutually exclusive)
    parser.add_argument(
        "-i",
        "--input",
        required=False,
        dest="input_file",
        default=None,
        help="Path to the input audio file (WAV, MP3, OGG, FLAC)",
    )

    parser.add_argument(
        "-f",
        "--folder",
        dest="folder",
        default=None,
        help="Path to a folder containing audio files to process (mutually exclusive with --input)",
    )

    # Optional arguments
    parser.add_argument(
        "-o",
        "--output",
        dest="output_file",
        default=None,
        help="Path to the output audio file (default: <input>_extended.<ext>)",
    )

    parser.add_argument(
        "-m",
        "--multiplier",
        type=float,
        default=5.0,
        help="Multiplier to scale silence duration (default: 5.0)",
    )

    parser.add_argument(
        "-t",
        "--threshold",
        type=float,
        default=-40.0,
        dest="threshold_db",
        help="Silence threshold in dBFS (default: -40.0)",
    )

    parser.add_argument(
        "-s",
        "--min-silence-duration",
        type=float,
        default=750.0,
        dest="min_silence_duration",
        help="Minimum silence duration in milliseconds (default: 750)",
    )

    parser.add_argument(
        "-b",
        "--overlap",
        type=float,
        default=150.0,
        dest="overlap_ms",
        help="Overlap buffer in ms before silence to preserve trailing speech (default: 150.0)",
    )

    parsed = parser.parse_args(args)

    # Validate arguments
    _validate_arguments(parsed)

    # Validate folder-specific settings
    if parsed.folder:
        _validate_folder(parsed)

    return parsed


def _validate_arguments(args: argparse.Namespace) -> None:
    """
    Validate the parsed arguments.

    Args:
        args: Parsed arguments namespace.

    Raises:
        SystemExit: If validation fails.
    """
    # Check mutual exclusivity of --input and --folder
    if args.input_file and args.folder:
        print("Error: Cannot specify both --input and --folder", file=sys.stderr)
        sys.exit(1)

    if not args.input_file and not args.folder:
        print("Error: Must specify either --input or --folder", file=sys.stderr)
        sys.exit(1)

    # Validate input file (only in single file mode)
    if args.input_file:
        is_valid, error_msg = validate_input_file(args.input_file)
        if not is_valid:
            print(f"Error: {error_msg}", file=sys.stderr)
            sys.exit(1)

        # Set default output file
        if args.output_file is None:
            args.output_file = generate_default_output(args.input_file)

        # Validate output directory is writable
        output_dir = str(Path(args.output_file).parent) or "."
        is_writable, error_msg = check_directory_writable(output_dir)
        if not is_writable:
            print(f"Error: {error_msg}", file=sys.stderr)
            sys.exit(1)

    # Validate multiplier
    if args.multiplier <= 0:
        print("Error: Multiplier must be greater than 0", file=sys.stderr)
        sys.exit(1)

    # Validate threshold (should be negative dBFS)
    if args.threshold_db >= 0:
        print("Error: Threshold must be a negative dBFS value", file=sys.stderr)
        sys.exit(1)

    # Validate minimum silence duration
    if args.min_silence_duration <= 0:
        print("Error: Minimum silence duration must be greater than 0", file=sys.stderr)
        sys.exit(1)


def _validate_folder(args: argparse.Namespace) -> None:
    """
    Validate the folder argument.

    Args:
        args: Parsed arguments namespace.

    Raises:
        SystemExit: If validation fails.
    """
    from utils import validate_folder

    is_valid, error_msg = validate_folder(args.folder)
    if not is_valid:
        print(f"Error: {error_msg}", file=sys.stderr)
        sys.exit(1)
