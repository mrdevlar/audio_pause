"""
Audio processing module for the Audio Pause Extension Tool.

Handles loading, manipulating, and saving audio files.
"""

from pathlib import Path
from typing import List, Tuple

from pydub import AudioSegment

from utils import get_output_format


# Map file extensions to pydub loading methods
_AUDIO_LOADERS = {
    ".wav": "wav",
    ".mp3": "mp3",
    ".ogg": "ogg",
    ".flac": "flac",
}


def load_audio(file_path: str) -> AudioSegment:
    """
    Load an audio file into an AudioSegment.

    Args:
        file_path: Path to the audio file.

    Returns:
        Loaded AudioSegment.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the format is not supported.
        Exception: If the file cannot be decoded (e.g., ffmpeg not installed).
    """
    path = Path(file_path)
    extension = path.suffix.lower()

    if extension not in _AUDIO_LOADERS:
        raise ValueError(f"Unsupported audio format: {extension}")

    try:
        audio = AudioSegment.from_file(str(path), format=_AUDIO_LOADERS[extension])
        return audio
    except Exception as e:
        error_msg = str(e).lower()

        if "ffmpeg" in error_msg or "libav" in error_msg:
            raise RuntimeError(
                f"Failed to decode {file_path}. Make sure ffmpeg is installed and in PATH.\n"
                f"Details: {e}"
            ) from e
        elif "invalid" in error_msg or "corrupt" in error_msg or "decode" in error_msg:
            raise ValueError(
                f"Invalid or corrupted audio file: {file_path}\nDetails: {e}"
            ) from e
        else:
            raise


def save_audio(audio_segment: AudioSegment, output_path: str) -> None:
    """
    Save an AudioSegment to a file.

    Args:
        audio_segment: The audio segment to save.
        output_path: Path for the output file.

    Raises:
        ValueError: If the output format is not supported.
        PermissionError: If the output directory is not writable.
    """
    try:
        export_format = get_output_format(output_path)
        audio_segment.export(output_path, format=export_format)
    except ValueError:
        raise
    except PermissionError as e:
        raise PermissionError(
            f"Cannot write to output path: {output_path}\n"
            f"Check directory permissions."
        ) from e
    except Exception as e:
        raise RuntimeError(f"Failed to save audio to {output_path}: {e}") from e


def extend_silence(
    audio_segment: AudioSegment,
    silence_ranges: List[Tuple[float, float]],
    multiplier: float,
    overlap_ms: float = 150.0,
) -> AudioSegment:
    """
    Extend silence regions in an audio segment by a multiplier factor.

    This function creates a new AudioSegment with all detected silence
    regions scaled by the given multiplier.

    Algorithm:
        1. Build the output segment by iterating through the audio
        2. For each region between silence segments, copy the audio
           with an overlap buffer extending into the silence boundary
           to preserve trailing speech
        3. For each silence segment, generate extended silence
        4. Handle edge cases (silence at start, end, or no silence)

    Args:
        audio_segment: Original audio segment.
        silence_ranges: List of (start_ms, end_ms) tuples for silence regions.
        multiplier: Factor to scale each silence duration.
        overlap_ms: Extra milliseconds to include before each silence boundary
            to preserve trailing speech that may fade into silence (default: 150.0).

    Returns:
        New AudioSegment with extended silence regions.
    """
    if not silence_ranges:
        # No silence to extend, return a copy
        return audio_segment[:]

    # Sort ranges by start time (should already be sorted, but ensure it)
    sorted_ranges = sorted(silence_ranges, key=lambda r: r[0])

    # Create empty output segment (use first segment's properties)
    # Start with silence of same properties as original
    output = AudioSegment.empty()

    # Track position in original audio
    original_duration = len(audio_segment)
    last_end = 0.0

    for start_ms, end_ms in sorted_ranges:
        # Add non-silence audio before this silence region
        # Use overlap buffer to preserve trailing speech fading into silence
        copy_end = min(start_ms + overlap_ms, end_ms)
        if start_ms > last_end:
            audio_portion = audio_segment[last_end:copy_end]
            output = output + audio_portion

        # Calculate new silence duration
        original_silence_duration = end_ms - start_ms
        new_silence_duration = original_silence_duration * multiplier

        # Create extended silence with same audio properties
        extended_silence = create_silence(
            duration_ms=new_silence_duration,
            frame_rate=audio_segment.frame_rate,
            sample_width=audio_segment.sample_width,
            channels=audio_segment.channels,
        )
        output = output + extended_silence

        last_end = end_ms

    # Add remaining audio after last silence region
    if last_end < original_duration:
        remaining_audio = audio_segment[int(last_end):]
        output = output + remaining_audio

    return output


def create_silence(
    duration_ms: float,
    frame_rate: int = 44100,
    sample_width: int = 2,
    channels: int = 2,
) -> AudioSegment:
    """
    Create a silent AudioSegment of specified duration and properties.

    Args:
        duration_ms: Duration in milliseconds.
        frame_rate: Sample rate in Hz.
        sample_width: Sample width in bytes (1, 2, or 4).
        channels: Number of audio channels (1 for mono, 2 for stereo).

    Returns:
        Silent AudioSegment.
    """
    return AudioSegment.silent(
        duration=int(duration_ms),
        frame_rate=frame_rate,
    )


def print_processing_report(
    input_path: str,
    output_path: str,
    audio_duration_ms: float,
    extended_duration_ms: float,
    silence_stats,
    multiplier: float,
) -> None:
    """
    Print a processing summary report.

    Args:
        input_path: Path to input file.
        output_path: Path to output file.
        audio_duration_ms: Original audio duration.
        extended_duration_ms: Extended audio duration.
        silence_stats: SilenceStats object with original silence info.
        multiplier: The multiplier used for extension.
    """
    from utils import format_duration_short

    increase = extended_duration_ms - audio_duration_ms

    print("\n" + "=" * 50)
    print("=== Audio Pause Extension Report ===")
    print("=" * 50)
    print(f"  Input file:     {input_path}")
    print(f"  Output file:    {output_path}")
    print(f"  Input duration:  {format_duration_short(audio_duration_ms)}")
    print(f"  Output duration: {format_duration_short(extended_duration_ms)}")
    print(f"  Silence multiplier: {multiplier}x")
    print("-" * 50)
    print("  Silence Analysis:")
    print(f"    Original silence duration:  {format_duration_short(silence_stats.total_silence_ms)}")
    print(f"    Extended silence duration:  {format_duration_short(silence_stats.total_silence_ms * multiplier)}")
    print(f"    Silence increase:           {format_duration_short(silence_stats.total_silence_ms * (multiplier - 1))}")
    print("=" * 50)
    print(f"  Processing complete!")
    print("=" * 50)
