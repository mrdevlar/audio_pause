"""
Silence detection module for the Audio Pause Extension Tool.

Provides functions to detect silence regions in audio segments
and analyze silence statistics.
"""

from dataclasses import dataclass
from typing import List, Tuple

from pydub import AudioSegment
from pydub.silence import detect_silence


@dataclass
class SilenceStats:
    """Statistics about detected silence in an audio segment."""
    total_silence_ms: float
    silence_count: int
    avg_silence_duration_ms: float
    min_silence_duration_ms: float
    max_silence_duration_ms: float
    ranges: List[Tuple[float, float]]


def detect_silence_ranges(
    audio_segment: AudioSegment,
    threshold_db: float = -40.0,
    min_duration: float = 1000.0,
) -> List[Tuple[float, float]]:
    """
    Detect silence ranges in an audio segment.

    Uses pydub's built-in silence detection with configurable parameters.

    Args:
        audio_segment: The audio segment to analyze.
        threshold_db: dBFS threshold below which samples are considered silent.
        min_duration: Minimum silence segment duration in milliseconds.

    Returns:
        List of (start_ms, end_ms) tuples for each detected silence region.
        Only includes regions with duration >= min_duration.
    """
    # Use pydub's silence detection
    raw_ranges = detect_silence(
        audio_segment,
        silence_thresh=threshold_db,
        min_silence_len=int(min_duration),
    )

    # raw_ranges is already a list of [start, end] pairs from pydub
    # Filter to ensure minimum duration is met (pydub should handle this,
    # but we verify for safety)
    filtered_ranges = []
    for start_ms, end_ms in raw_ranges:
        duration = end_ms - start_ms
        if duration >= min_duration:
            filtered_ranges.append((start_ms, end_ms))

    return filtered_ranges


def analyze_silence(
    audio_segment: AudioSegment,
    threshold_db: float = -40.0,
    min_duration: float = 1000.0,
) -> SilenceStats:
    """
    Analyze silence in an audio segment and return comprehensive statistics.

    Args:
        audio_segment: The audio segment to analyze.
        threshold_db: dBFS threshold below which samples are considered silent.
        min_duration: Minimum silence segment duration in milliseconds.

    Returns:
        SilenceStats dataclass with detailed silence statistics.
    """
    ranges = detect_silence_ranges(
        audio_segment,
        threshold_db=threshold_db,
        min_duration=min_duration,
    )

    if not ranges:
        return SilenceStats(
            total_silence_ms=0.0,
            silence_count=0,
            avg_silence_duration_ms=0.0,
            min_silence_duration_ms=0.0,
            max_silence_duration_ms=0.0,
            ranges=[],
        )

    durations = [end - start for start, end in ranges]
    total_silence = sum(durations)

    return SilenceStats(
        total_silence_ms=total_silence,
        silence_count=len(ranges),
        avg_silence_duration_ms=total_silence / len(ranges),
        min_silence_duration_ms=min(durations),
        max_silence_duration_ms=max(durations),
        ranges=ranges,
    )


def print_silence_stats(stats: SilenceStats, audio_duration_ms: float) -> None:
    """
    Print silence analysis statistics to stdout.

    Args:
        stats: SilenceStats from analyze_silence().
        audio_duration_ms: Total audio duration in milliseconds.
    """
    from utils import format_duration_short, format_duration

    print("\n=== Silence Analysis ===")
    print(f"  Total silence regions found: {stats.silence_count}")
    print(f"  Original silence duration:   {format_duration_short(stats.total_silence_ms)} ({format_duration(stats.total_silence_ms)})")
    print(f"  Average silence duration:    {format_duration_short(stats.avg_silence_duration_ms)}")
    print(f"  Shortest silence:            {format_duration_short(stats.min_silence_duration_ms)}")
    print(f"  Longest silence:             {format_duration_short(stats.max_silence_duration_ms)}")

    if audio_duration_ms > 0:
        silence_percentage = (stats.total_silence_ms / audio_duration_ms) * 100
        print(f"  Silence percentage:          {silence_percentage:.1f}%")

    # Print individual ranges (up to first 10)
    if stats.ranges:
        print("\n  Silence regions (first 10):")
        for i, (start, end) in enumerate(stats.ranges[:10]):
            duration = end - start
            print(f"    [{i+1:2d}] {format_duration_short(start):>12} - {format_duration_short(end):>12}  ({format_duration_short(duration)})")

        if len(stats.ranges) > 10:
            print(f"    ... and {len(stats.ranges) - 10} more regions")
