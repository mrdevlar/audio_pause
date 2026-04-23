"""
Utility functions for the Audio Pause Extension Tool.

Provides helper functions for file validation, formatting, and audio metadata.
"""

import os
from pathlib import Path
from typing import Dict, Optional

from pydub import AudioSegment

# Supported audio file extensions (lowercase)
SUPPORTED_EXTENSIONS = {
    ".wav": "wav",
    ".mp3": "mp3",
    ".ogg": "ogg",
    ".flac": "flac",
}


def validate_input_file(file_path: str) -> tuple[bool, str]:
    """
    Validate that the input file exists and has a supported extension.

    Args:
        file_path: Path to the input audio file.

    Returns:
        Tuple of (is_valid, error_message).
        If valid, error_message is an empty string.
    """
    path = Path(file_path)

    if not path.exists():
        return False, f"File not found: {file_path}"

    if not path.is_file():
        return False, f"Not a file: {file_path}"

    extension = path.suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(SUPPORTED_EXTENSIONS.keys())
        return False, (
            f"Unsupported format: {path.suffix}\n"
            f"Supported formats: {supported}"
        )

    return True, ""


def generate_default_output(input_path: str) -> str:
    """
    Generate a default output filename based on the input filename.

    The output file will have '_extended' inserted before the extension.
    Example: 'recording.mp3' -> 'recording_extended.mp3'

    Args:
        input_path: Path to the input audio file.

    Returns:
        Default output file path string.
    """
    path = Path(input_path)
    output_name = f"{path.stem}_extended{path.suffix}"
    return str(path.with_name(output_name))


def format_duration(ms: float) -> str:
    """
    Format milliseconds to a human-readable duration string.

    Format: HH:MM:SS.mmm

    Args:
        ms: Duration in milliseconds.

    Returns:
        Formatted duration string.
    """
    if ms < 0:
        ms = 0.0

    total_ms = int(ms)
    hours = total_ms // 3_600_000
    remaining = total_ms % 3_600_000
    minutes = remaining // 60_000
    remaining = remaining % 60_000
    seconds = remaining // 1000
    milliseconds = remaining % 1000

    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{milliseconds:03d}"


def format_duration_short(ms: float) -> str:
    """
    Format milliseconds to a short human-readable duration string.

    Format: HH:MM:SS (without milliseconds)

    Args:
        ms: Duration in milliseconds.

    Returns:
        Short formatted duration string.
    """
    if ms < 0:
        ms = 0.0

    total_ms = int(ms)
    hours = total_ms // 3_600_000
    remaining = total_ms % 3_600_000
    minutes = remaining // 60_000
    remaining = remaining % 60_000
    seconds = remaining // 1000

    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    else:
        return f"{minutes:02d}:{seconds:02d}"


def get_audio_info(file_path: str) -> Dict:
    """
    Extract metadata about an audio file.

    Args:
        file_path: Path to the audio file.

    Returns:
        Dictionary containing audio metadata:
        - duration_ms: Duration in milliseconds
        - frame_rate: Sample rate in Hz
        - channels: Number of audio channels
        - sample_width: Sample width in bytes
        - format: Audio format string
    """
    audio = AudioSegment.from_file(file_path)

    return {
        "duration_ms": len(audio),
        "frame_rate": audio.frame_rate,
        "channels": audio.channels,
        "sample_width": audio.sample_width,
        "format": audio.format,
        "bitrate": audio.bitrate if hasattr(audio, "bitrate") else None,
    }


def get_output_format(output_path: str) -> str:
    """
    Get the export format string based on the output file extension.

    Args:
        output_path: Path to the output file.

    Returns:
        Format string for pydub export.

    Raises:
        ValueError: If the output file extension is not supported.
    """
    path = Path(output_path)
    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(SUPPORTED_EXTENSIONS.keys())
        raise ValueError(
            f"Unsupported output format: {extension}\n"
            f"Supported formats: {supported}"
        )

    return SUPPORTED_EXTENSIONS[extension]


def check_directory_writable(directory: str) -> tuple[bool, str]:
    """
    Check if the specified directory is writable.

    Args:
        directory: Path to the directory to check.

    Returns:
        Tuple of (is_writable, error_message).
    """
    if not os.path.exists(directory):
        # If directory doesn't exist, check parent
        parent = Path(directory).parent
        if parent.exists():
            try:
                test_file = parent / ".write_test"
                test_file.touch()
                test_file.unlink()
                return True, ""
            except PermissionError:
                return False, f"Directory not writable (permission denied): {parent}"
        else:
            return False, f"Directory does not exist: {directory}"

    try:
        test_file = Path(directory) / ".write_test"
        test_file.touch()
        test_file.unlink()
        return True, ""
    except PermissionError:
        return False, f"Directory not writable (permission denied): {directory}"
