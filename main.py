#!/usr/bin/env python3
"""
Audio Pause Extension Tool

Main entry point for extending silence duration in audio recordings.

Usage:
    python main.py -i <input_file> [-o <output_file>] [options]
    python main.py -f <folder> [options]

Examples:
    python main.py -i recording.mp3 -o extended.mp3
    python main.py -i podcast.ogg -m 3.0 -t -35.0
    python main.py -i music.flac -s 500 -m 2.0
    python main.py -f ./recordings -m 3.0 -t -35.0
"""

import sys
import time

from cli import parse_arguments
from silence_detector import detect_silence_ranges, analyze_silence, print_silence_stats
from audio_processor import load_audio, save_audio, extend_silence, print_processing_report
from utils import get_audio_files, generate_default_output


def process_single_file(args, input_path, output_path):
    """
    Process a single audio file with the given arguments.

    This is an extracted helper from main() to enable reuse in folder mode.

    Args:
        args: Parsed arguments namespace.
        input_path: Path to the input audio file.
        output_path: Path to the output audio file.

    Returns:
        Dictionary with processing results.
    """
    # Step 1: Load audio file
    start_time = time.time()

    try:
        audio_segment = load_audio(input_path)
    except FileNotFoundError:
        raise FileNotFoundError(f"File not found: {input_path}")
    except ValueError as e:
        raise ValueError(f"Invalid audio file: {e}")
    except RuntimeError as e:
        raise RuntimeError(f"Failed to decode audio: {e}")

    load_time = time.time() - start_time
    print(f"  Loaded in {load_time:.2f}s")
    print(f"  Duration: {len(audio_segment)} ms")
    print(f"  Channels: {audio_segment.channels}")
    print(f"  Sample rate: {audio_segment.frame_rate} Hz")
    print(f"  Sample width: {audio_segment.sample_width} bytes")

    # Step 2: Detect silence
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
        print(f"\nNo changes applied. Original audio saved as: {output_path}")
        save_audio(audio_segment, output_path)
        
        return {
            "original_duration": len(audio_segment),
            "extended_duration": len(audio_segment),
            "silence_count": 0,
            "original_silence_ms": 0,
            "extended_silence_ms": 0,
            "status": "no_silence",
        }

    print_silence_stats(silence_stats, len(audio_segment))

    # Step 3: Extend silence
    print("\n  Extending silence regions...")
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
    print("  Saving output file...")
    start_time = time.time()

    try:
        save_audio(extended_audio, output_path)
    except PermissionError as e:
        raise PermissionError(f"Cannot write to output: {e}")
    except RuntimeError as e:
        raise RuntimeError(f"Failed to save audio: {e}")

    save_time = time.time() - start_time
    print(f"  Saved in {save_time:.2f}s")

    # Analyze extended silence for report
    silence_stats_extended = analyze_silence(
        extended_audio,
        threshold_db=args.threshold_db,
        min_duration=args.min_silence_duration,
    )

    return {
        "original_duration": len(audio_segment),
        "extended_duration": len(extended_audio),
        "silence_count": silence_stats.silence_count,
        "original_silence_ms": silence_stats.total_silence_ms,
        "extended_silence_ms": silence_stats_extended.total_silence_ms,
        "status": "success",
    }


def print_batch_summary(results, success_count, failure_count):
    """
    Print a summary of the batch processing run.

    Args:
        results: List of per-file result dictionaries.
        success_count: Number of successfully processed files.
        failure_count: Number of failed files.
    """
    total = len(results)
    
    print()
    print("=" * 50)
    print("=== Batch Processing Summary ===")
    print("=" * 50)
    print(f"  Total files:  {total}")
    print(f"  Successful:   {success_count}")
    print(f"  Failed:       {failure_count}")
    print("-" * 50)

    # Print per-file details
    if results:
        print()
        print("File Details:")
        for result in results:
            if result["status"] == "success":
                print(f"  [OK] {result['input']} -> {result['output']}")
            elif result["status"] == "no_silence":
                print(f"  [NO SILENCE] {result['input']} -> {result['output']}")
            else:
                print(f"  [FAIL] {result['input']}: {result.get('error', 'unknown error')}")

    print("=" * 50)


def process_folder(args, audio_files):
    """
    Process all audio files in a folder with the same parameters.

    Args:
        args: Parsed arguments namespace.
        audio_files: List of audio file paths to process.

    Returns:
        Tuple of (success_count, failure_count, results_list).
    """
    print("=" * 50)
    print("  Folder Processing Mode")
    print("=" * 50)
    print(f"  Folder:         {args.folder}")
    print(f"  Files:          {len(audio_files)}")
    print(f"  Multiplier:     {args.multiplier}x")
    print(f"  Threshold:      {args.threshold_db} dBFS")
    print(f"  Min silence:    {args.min_silence_duration} ms")
    print(f"  Overlap buffer: {args.overlap_ms} ms")
    print("-" * 50)
    print(f"  Processing {len(audio_files)} file(s)...")
    print()

    success_count = 0
    failure_count = 0
    results = []

    for i, file_path in enumerate(audio_files, 1):
        print(f"[{i}/{len(audio_files)}] Processing: {file_path}")
        print("-" * 50)

        try:
            # Generate output path (same directory, _pauses suffix)
            output_path = generate_default_output(file_path)

            # Process the file
            result = process_single_file(args, file_path, output_path)
            result["input"] = file_path
            result["output"] = output_path
            results.append(result)
            success_count += 1
            print()

        except Exception as e:
            error_msg = str(e)
            print(f"  ERROR: {error_msg}", file=sys.stderr)
            results.append({
                "input": file_path,
                "output": None,
                "status": "failed",
                "error": error_msg,
            })
            failure_count += 1
            print()

    # Print batch summary
    print_batch_summary(results, success_count, failure_count)

    return success_count, failure_count, results


def main():
    """Main function to orchestrate the audio processing workflow."""
    # Parse command-line arguments
    args = parse_arguments()

    if args.folder:
        # Folder processing mode
        audio_files = get_audio_files(args.folder)
        process_folder(args, audio_files)

    else:
        # Single file mode
        print("=" * 50)
        print("  Audio Pause Extension Tool")
        print("=" * 50)
        print(f"\nInput:  {args.input_file}")
        print(f"Output: {args.output_file}")
        print(f"Multiplier: {args.multiplier}x")
        print(f"Threshold: {args.threshold_db} dBFS")
        print(f"Min silence: {args.min_silence_duration} ms")
        print(f"Overlap buffer: {args.overlap_ms} ms")

        # Process single file
        print("\nProcessing file...")
        print("-" * 50)

        result = process_single_file(args, args.input_file, args.output_file)

        # Print detailed report for single file mode
        if result["status"] == "success":
            print_processing_report(
                args.input_file,
                args.output_file,
                result["original_duration"],
                result["extended_duration"],
                type("SilenceStats", (), {
                    "silence_count": result["silence_count"],
                    "total_silence_ms": result["original_silence_ms"],
                    "ranges": [],
                })(),
                args.multiplier,
            )
        elif result["status"] == "no_silence":
            print("\nNo silence regions detected. Original audio saved.")

        print("\nDone!")


if __name__ == "__main__":
    main()
