#!/usr/bin/env python3
"""
Audio Pause Extension Tool

Main entry point for extending silence duration in audio recordings.

Usage:
    python main.py -i <input_file> [-o <output_file>] [options]

Examples:
    python main.py -i recording.mp3 -o extended.mp3
    python main.py -i podcast.ogg -m 3.0 -t -35.0
    python main.py -i music.flac -s 500 -m 2.0
"""

import sys
import time

from cli import parse_arguments
from silence_detector import detect_silence_ranges, analyze_silence, print_silence_stats
from audio_processor import load_audio, save_audio, extend_silence, print_processing_report


def main():
    """Main function to orchestrate the audio processing workflow."""
    # Parse command-line arguments
    args = parse_arguments()

    print("=" * 50)
    print("  Audio Pause Extension Tool")
    print("=" * 50)
    print(f"\nInput:  {args.input_file}")
    print(f"Output: {args.output_file}")
    print(f"Multiplier: {args.multiplier}x")
    print(f"Threshold: {args.threshold_db} dBFS")
    print(f"Min silence: {args.min_silence_duration} ms")
    print(f"Overlap buffer: {args.overlap_ms} ms")

    # Step 1: Load audio file
    print("\n[1/4] Loading audio file...")
    start_time = time.time()

    try:
        audio_segment = load_audio(args.input_file)
    except FileNotFoundError:
        print(f"Error: File not found: {args.input_file}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    load_time = time.time() - start_time
    print(f"  Loaded in {load_time:.2f}s")
    print(f"  Duration: {len(audio_segment)} ms")
    print(f"  Channels: {audio_segment.channels}")
    print(f"  Sample rate: {audio_segment.frame_rate} Hz")
    print(f"  Sample width: {audio_segment.sample_width} bytes")

    # Step 2: Detect silence
    print("\n[2/4] Detecting silence regions...")
    start_time = time.time()

    silence_stats = analyze_silence(
        audio_segment,
        threshold_db=args.threshold_db,
        min_duration=args.min_silence_duration,
    )

    detect_time = time.time() - start_time
    print(f"  Analysis complete in {detect_time:.2f}s")

    if silence_stats.silence_count == 0:
        print("\n  No silence regions found!")
        print("  Try adjusting the threshold or minimum silence duration.")
        print("\n  Tip: Lower the threshold (e.g., -50.0) to detect quieter silence.")
        print("  Tip: Lower the minimum silence duration to detect shorter pauses.")

        # Still save the original audio if no silence found
        print(f"\nNo changes applied. Original audio saved as: {args.output_file}")
        save_audio(audio_segment, args.output_file)
        print("Done!")
        return

    print_silence_stats(silence_stats, len(audio_segment))

    # Step 3: Extend silence
    print("\n[3/4] Extending silence regions...")
    start_time = time.time()

    extended_audio = extend_silence(
        audio_segment,
        silence_stats.ranges,
        args.multiplier,
        overlap_ms=args.overlap_ms,
    )

    process_time = time.time() - start_time
    print(f"  Processing complete in {process_time:.2f}s")
    print(f"  Original duration: {len(audio_segment)} ms")
    print(f"  Extended duration: {len(extended_audio)} ms")
    print(f"  Duration increase: {len(extended_audio) - len(audio_segment)} ms")

    # Step 4: Save output
    print("\n[4/4] Saving output file...")
    start_time = time.time()

    try:
        save_audio(extended_audio, args.output_file)
    except PermissionError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    save_time = time.time() - start_time
    print(f"  Saved in {save_time:.2f}s")

    # Print report
    silence_stats_extended = analyze_silence(
        extended_audio,
        threshold_db=args.threshold_db,
        min_duration=args.min_silence_duration,
    )

    print_processing_report(
        args.input_file,
        args.output_file,
        len(audio_segment),
        len(extended_audio),
        silence_stats_extended,
        args.multiplier,
    )


if __name__ == "__main__":
    main()
